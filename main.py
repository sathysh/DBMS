
import streamlit as st
import mysql.connector
from db_connection import get_connection

st.set_page_config(page_title="Online Retail Management System", layout="wide")

st.title("🛍️ Online Retail Management System")

# Section selector
section = st.sidebar.selectbox("Choose Section", [
    "View Products",
    "Add Product",
    "View Suppliers",
    "Add Supplier",
    "Place Order",
    "Restock Requests",
    "Alerts"
])

conn = get_connection()
cursor = conn.cursor(dictionary=True)


if section == "View Products":
    cursor.execute("SELECT * FROM Product")
    rows = cursor.fetchall()
    st.subheader("📦 All Products")
    st.dataframe(rows)

elif section == "Add Product":
    st.subheader("➕ Add New Product")
    with st.form("add_product"):
        name = st.text_input("Product Name")
        category = st.text_input("Category")
        price = st.number_input("Price", min_value=0.0)
        stock = st.number_input("Stock Quantity", min_value=0)
        reorder_level = st.number_input("Reorder Level", min_value=0)
        demand = st.selectbox("Demand Trend", ["High", "Medium", "Low"])
        supplier_id = st.number_input("Supplier ID", min_value=1)
        submit = st.form_submit_button("Add Product")
        if submit:
            query = """
                INSERT INTO Product (Product_Name, Category, Price, Stock_Quantity, Reorder_Level, Demand_Trend, Supplier_ID)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (name, category, price, stock, reorder_level, demand, supplier_id))
            conn.commit()
            st.success("✅ Product added successfully!")


elif section == "View Suppliers":
    st.subheader("🏢 All Suppliers")
    cursor.execute("SELECT * FROM Supplier")
    st.dataframe(cursor.fetchall())

elif section == "Add Supplier":
    st.subheader("➕ Add New Supplier")
    with st.form("add_supplier"):
        name = st.text_input("Supplier Name")
        contact = st.text_input("Contact Info")
        lead_time = st.number_input("Lead Time (days)", min_value=1)
        score = st.slider("Reliability Score", 0, 100, 80)
        submit = st.form_submit_button("Add Supplier")
        if submit:
            query = """
                INSERT INTO Supplier (Name, Contact_Info, Lead_Time, Reliability_Score)
                VALUES (%s, %s, %s, %s)
            """
            cursor.execute(query, (name, contact, lead_time, score))
            conn.commit()
            st.success("✅ Supplier added successfully!")


elif section == "Place Order":
    st.subheader("🧾 Place New Order")
    with st.form("order_form"):
        customer_id = st.text_input("Customer ID")
        product_data = []

        # Add a form to enter products and quantities
        product_count = st.number_input("Number of Products", min_value=1, max_value=10, step=1)

        for i in range(product_count):
            product_id = st.number_input(f"Product {i+1} ID", min_value=1)
            quantity = st.number_input(f"Product {i+1} Quantity", min_value=1)
            product_data.append({'Product_ID': product_id, 'Quantity': quantity})

        submit = st.form_submit_button("Place Order")

        if submit:
            try:
                # Step 1: Check if stock is available for each product
                insufficient_stock = []
                for product in product_data:
                    product_id = product['Product_ID']
                    quantity = product['Quantity']
                    cursor.execute("SELECT Stock_Quantity FROM Product WHERE Product_ID = %s", (product_id,))
                    product_details = cursor.fetchone()
                    if product_details:
                        stock_quantity = product_details['Stock_Quantity']
                        if quantity > stock_quantity:
                            insufficient_stock.append({
                                'Product_ID': product_id,
                                'Available_Stock': stock_quantity,
                                'Requested_Quantity': quantity
                            })

                if insufficient_stock:
                    for item in insufficient_stock:
                        st.error(f"❌ Insufficient stock for Product {item['Product_ID']}! Available: {item['Available_Stock']}, Requested: {item['Requested_Quantity']}")
                    st.stop()  # Stop further execution if there's insufficient stock

                # Step 2: Calculate the total amount for the order
                total_amount = 0
                order_details = []
                for product in product_data:
                    product_id = product['Product_ID']
                    quantity = product['Quantity']
                    cursor.execute("SELECT Price FROM Product WHERE Product_ID = %s", (product_id,))
                    price = cursor.fetchone()['Price']
                    if quantity > 0:  # Only proceed if quantity is > 0
                        subtotal = price * quantity
                        total_amount += subtotal
                        order_details.append((product_id, quantity, subtotal))

                if total_amount == 0:
                    st.error("❌ No products selected!")
                    st.stop()  # Stops the rest of the execution

                # Step 3: Create the order in the OrderTable
                query = "INSERT INTO OrderTable (Customer_ID, Order_Date, Total_Amount) VALUES (%s, CURDATE(), %s)"
                cursor.execute(query, (customer_id, total_amount))
                order_id = cursor.lastrowid

                # Step 4: Insert the order details into the Order_Detail table
                for order_detail in order_details:
                    query2 = """
                        INSERT INTO Order_Detail (Order_ID, Product_ID, Quantity, Subtotal)
                        VALUES (%s, %s, %s, %s)
                    """
                    cursor.execute(query2, (order_id, order_detail[0], order_detail[1], order_detail[2]))

                # Step 5: Update stock and check for low stock
                for order_detail in order_details:
                    cursor.execute("SELECT Stock_Quantity, Reorder_Level FROM Product WHERE Product_ID = %s", 
                                   (order_detail[0],))
                    product = cursor.fetchone()
                    new_stock_quantity = product['Stock_Quantity'] - order_detail[1]
                    cursor.execute("UPDATE Product SET Stock_Quantity = %s WHERE Product_ID = %s", 
                                   (new_stock_quantity, order_detail[0]))

                    # Step 6: Check for low stock and create restock request
                    if new_stock_quantity <= product['Reorder_Level']:
                        restock_query = """
                            INSERT INTO Restock_Request (Product_ID, Quantity_Requested, Request_Date, Status)
                            VALUES (%s, %s, CURDATE(), 'Pending')
                        """
                        cursor.execute(restock_query, (order_detail[0], product['Reorder_Level']))

                        # Create an alert for low stock
                        alert_query = """
                            INSERT INTO Alert_System (Product_ID, Alert_Type, Triggered_On, Action_Taken)
                            VALUES (%s, 'Low Stock', CURDATE(), 'Restock Requested')
                        """
                        cursor.execute(alert_query, (order_detail[0],))

                conn.commit()
                st.success(f"✅ Order placed successfully! Total Amount: {total_amount}")

            except mysql.connector.Error as err:
                st.error(f"❌ Error: {err}")


elif section == "Restock Requests":
    st.subheader("📦 Restock Requests")
    cursor.execute("SELECT * FROM Restock_Request")
    st.dataframe(cursor.fetchall())


elif section == "Alerts":
    st.subheader("⚠️ Low Stock Alerts")
    cursor.execute("SELECT * FROM Alert_System")
    st.dataframe(cursor.fetchall())

conn.close()
