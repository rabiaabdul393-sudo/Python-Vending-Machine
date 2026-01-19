import sqlite3  # Library for interacting with SQLite databases
import socket  # Library for creating network sockets
import json  # Library for working with JSON data
import threading  # Library for creating and managing threads

# Defining the name of the SQLite database file
DB_NAME = 'vending_machine.db'

# Connecting to the SQLite database
conn = sqlite3.connect(DB_NAME, check_same_thread=False)
cursor = conn.cursor()

# Database initializing

# Creating the required tables in the database
def create_tables():
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        price REAL NOT NULL,
        stock INTEGER NOT NULL
    )
    ''')
# Creating  transactions table to store information  about all the  past transactions
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        total_cost REAL NOT NULL,
        date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
# Creating the cart table to store information about the current shopping cart
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS cart (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER,
        quantity INTEGER,
        FOREIGN KEY (product_id) REFERENCES products(id)
    )
    ''')
# Commit the changes to the database
    conn.commit()
# Populate the products table with initial data
def populate_products():
    cursor.execute('DELETE FROM products')
    conn.commit()
# Defining the initial products to be inserted into the database
    new_products = [
        ("Volleyball", 500.0, 17),
        ("Football", 545.0, 2),
        ("Basketball", 450.0, 3),
        ("Throwball", 250.0, 27),
        ("Baseball", 50.0, 30),
        ("Cricketball", 270.0, 27),
        ("Golfball", 700.0, 27),
    ]

# Inserting the initial products into the database
    cursor.executemany('INSERT INTO products (name, price, stock) VALUES (?, ?, ?)', new_products)# '(?, ?, ?)'place holders for values to be provided later

# Commit the changes to the database
    conn.commit()


#creating a function to view the products
def view_products():
    #SQL query selecting all records from the 'products' table
    cursor.execute('SELECT * FROM products')
    return [
        {'id': row[0], 'name': row[1], 'price': row[2], 'stock': row[3]}
        for row in cursor.fetchall()# The fetchall() retrieves all rows of a query result
    ]

#creating a function to add to cart

def add_to_cart(product_id, quantity):
    cursor.execute('SELECT stock FROM products WHERE id = ?', (product_id,))
    product = cursor.fetchone()
#checks the products exixtence and if its greater than or equal to the  requested quantity
    if product and product[0] >= quantity:
        cursor.execute('INSERT INTO cart (product_id, quantity) VALUES (?, ?)', (product_id, quantity))

# Updating the stock of the product in the products table by reducing the quantity added to the cart
        cursor.execute('UPDATE products SET stock = stock - ? WHERE id = ?', (quantity, product_id))
        conn.commit()
    # Return a success message
        return {"status": "success", "message": f"Added {quantity} item(s) to the cart."}
    # Returning an error message if stock is insufficient
    return {"status": "error", "message": "Not enough stock or product not found."}

#creating a function to view cart

def view_cart():

#SQL query to select product details and quantities from the cart
    cursor.execute('''
    SELECT products.id, products.name, products.price, cart.quantity 
    FROM cart 
    JOIN products ON cart.product_id = products.id
    ''')
    # Fetch all rows returned by the query and construct a list of dictionaries
    return [
        {
            'product_id': row[0], 'name': row[1], 'price': row[2],
            'quantity': row[3], 'total': row[2] * row[3]
        }
        for row in cursor.fetchall()
    ]


#creating a function to remove products from cart
def remove_from_cart(product_id):

#query to select the quantity of the specified product in the cart
    cursor.execute('SELECT quantity FROM cart WHERE product_id = ?', (product_id,))

    #fetching the result of the query; item will be None if the product is not in the cart
    item = cursor.fetchone()
#Checking if the item exists in the cart
    if item:
        cursor.execute('DELETE FROM cart WHERE product_id = ?', (product_id,))
        # Update the stock of the product in the products table by adding back the quantity
        cursor.execute('UPDATE products SET stock = stock + ? WHERE id = ?', (item[0], product_id))
        conn.commit()
        return {"status": "success", "message": "Item removed from cart."}
    return {"status": "error", "message": "Item not found in cart."}


#creating a function to checkout
def checkout():

    #query to to retrieve product IDs, quantities, and prices from the cart
    cursor.execute('''
    SELECT cart.product_id, cart.quantity, products.price
    FROM cart
    JOIN products ON cart.product_id = products.id
    ''')
    #calculating the total cost
    total_cost = sum(row[1] * row[2] for row in cursor.fetchall())
    cursor.execute('INSERT INTO transactions (total_cost) VALUES (?)', (total_cost,))#inserting new transaction into the transactions table
    cursor.execute('DELETE FROM cart')#after checkout cart becomes  empty
    conn.commit()
    return {"status": "success", "message": f"Checkout successful! Total cost: AED{total_cost:.2f}"}

#creating a function to view transactions
def view_transactions():
#query to view all the details from transactions
    cursor.execute('SELECT * FROM transactions')
    return [
    #Createing a dictionary for each row with id, total_cost, and date
        {'id': row[0], 'total_cost': row[1], 'date': row[2]}
        for row in cursor.fetchall()
    ]


#defining a function to manage communication with the connected client.
def handle_client(client_socket):
    try:
    #to constatntly listen for incoming data from the client
        while True:
            #recieve data from client with its buffer size
            data = client_socket.recv(1024)
            if not data:
                #closes the connection
                break
            request = json.loads(data.decode())#decodes and loads it as json object
            
            # Defining a dictionary of actions that maps request actions to corresponding functions
            actions = {
                "view_products": lambda req: {"status": "success", "products": view_products()},
                "add_to_cart": lambda req: add_to_cart(req["product_id"], req["quantity"]),
                "view_cart": lambda req: {"status": "success", "cart": view_cart()},
                "remove_from_cart": lambda req: remove_from_cart(req["product_id"]),
                "checkout": lambda req: checkout(),
                "view_transactions": lambda req: {"status": "success", "transactions": view_transactions()}
            }

            # Geting the appropriate action based on the request's action; if not found, return an error message
            response = actions.get(request["action"], lambda req: {"status": "error", "message": "Invalid action."})(request)
            
            client_socket.send(json.dumps(response).encode())# Send the response back to the client, encoding it as JSON
    except Exception as e:
        print(f"Error handling client: {e}")
    finally:
        client_socket.close()#ensuring client socket is closed when done

# Server Initialization

def server_program():
    # Create a TCP/IP socket using the context manager to ensure proper cleanup
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
        server_socket.bind(('127.0.0.1', 5000))
        server_socket.listen(5)
        # Enabling the server to accept connections, with a backlog of 5 clients
        print("Server listening on port 5000...")
        create_tables()# Create necessary database tables for the application
        populate_products()# Populate the products table with initial data

        while True:
        # Accept a new client connection and get the client socket and addres
            client_socket, addr = server_socket.accept()
            print(f"Connection from {addr}")
            # Start a new thread to handle the client connection
            threading.Thread(target=handle_client, args=(client_socket,)).start()
#entry point of the programme
if __name__ == "__main__":
    server_program()
