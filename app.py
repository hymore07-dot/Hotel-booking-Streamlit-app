import streamlit as st
import mysql.connector
import pandas as pd
import datetime

@st.cache_resource
def init_connection():
    return mysql.connector.connect(
        host=st.secrets["mysql"]["host"],
        user=st.secrets["mysql"]["user"],
        password=st.secrets["mysql"]["password"],
        database=st.secrets["mysql"]["database"]
    )

conn = init_connection()
cursor = conn.cursor(dictionary=True)

def get_available_rooms():
    cursor.execute("SELECT * FROM rooms WHERE is_available = TRUE")
    return cursor.fetchall()

def get_all_bookings():
    query = """
        SELECT b.id, b.customer_name, b.customer_phone, r.room_number, r.room_type, b.check_in, b.check_out 
        FROM bookings b
        JOIN rooms r ON b.room_id = r.id
    """
    cursor.execute(query)
    return cursor.fetchall()

def book_room(name, phone, room_id, check_in, check_out):
    try:
        cursor.execute(
            "INSERT INTO bookings (customer_name, customer_phone, room_id, check_in, check_out) VALUES (%s, %s, %s, %s, %s)",
            (name, phone, room_id, check_in, check_out)
        )
        cursor.execute("UPDATE rooms SET is_available = FALSE WHERE id = %s", (room_id,))
        conn.commit()
        return True
    except Exception as e:
        st.error(f"Error: {e}")
        return False

st.set_page_config(page_title="Grand Hotel Booking", layout="wide")
st.title("🏨 Grand Hotel Management System")

menu = ["Book a Room", "View Bookings", "Admin: Add Rooms"]
choice = st.sidebar.selectbox("Navigation", menu)

if choice == "Book a Room":
    st.subheader("Available Rooms")
    
    rooms = get_available_rooms()
    if not rooms:
        st.warning("Sorry, no rooms are currently available.")
    else:
        df_rooms = pd.DataFrame(rooms)
        st.dataframe(df_rooms[['room_number', 'room_type', 'price']], hide_index=True, use_container_width=True)

        st.markdown("---")
        st.subheader("Make a Booking")
        
        with st.form("booking_form"):
            col1, col2 = st.columns(2)
            with col1:
                customer_name = st.text_input("Full Name")
                customer_phone = st.text_input("Phone Number")
            with col2:
                check_in_date = st.date_input("Check-in Date", min_value=datetime.date.today())
                check_out_date = st.date_input("Check-out Date", min_value=check_in_date + datetime.timedelta(days=1))
            
            room_options = {f"Room {r['room_number']} - {r['room_type']} (₹{r['price']})": r['id'] for r in rooms}
            selected_room_label = st.selectbox("Select Room", options=list(room_options.keys()))
            
            submit_button = st.form_submit_button("Confirm Booking")

            if submit_button:
                if not customer_name or not customer_phone:
                    st.error("Please fill in all customer details.")
                else:
                    room_id = room_options[selected_room_label]
                    if book_room(customer_name, customer_phone, room_id, check_in_date, check_out_date):
                        st.success(f"Booking confirmed for {customer_name}! Room locked.")
                        st.rerun()

elif choice == "View Bookings":
    st.subheader("Current Active Bookings")
    bookings = get_all_bookings()
    
    if bookings:
        df_bookings = pd.DataFrame(bookings)
        st.dataframe(df_bookings, hide_index=True, use_container_width=True)
    else:
        st.info("No active bookings found.")

elif choice == "Admin: Add Rooms":
    st.subheader("Add a New Room")
    
    with st.form("add_room_form"):
        r_num = st.text_input("Room Number (e.g., 401)")
        r_type = st.selectbox("Room Type", ["Standard", "Deluxe", "Suite", "Presidential"])
        r_price = st.number_input("Price per Night", min_value=500, step=100)
        
        add_btn = st.form_submit_button("Add Room")
        
        if add_btn:
            try:
                cursor.execute(
                    "INSERT INTO rooms (room_number, room_type, price) VALUES (%s, %s, %s)",
                    (r_num, r_type, r_price)
                )
                conn.commit()
                st.success(f"Room {r_num} added successfully!")
            except mysql.connector.IntegrityError:
                st.error("Error: Room number already exists.")