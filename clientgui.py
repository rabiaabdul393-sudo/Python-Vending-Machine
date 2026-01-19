import tkinter as tk  # Import the tkinter library for creating GUI applications
from tkinter import messagebox, simpledialog  # Importing specific modules from tkinter for message boxes and simple dialogs
import socket  # Import the socket library for network communication
import json  # Import the json library for handling JSON data

# Server connection details
HOST = '127.0.0.1'  # IP address of the server
PORT = 5000  # Port number the server is listening on

# Creating a class to manage all the functions
class VendingMachineClient:


    def __init__(self, root):
        """
        Initialize the VendingMachineClient class.
        
        Parameters:
        root (tk.Tk): The main application window.
        """
       
        self.root = root  # Store the main application window
        # Setting the title and background color of the window
        self.root.title("Vending Machine")
        self.root.configure(bg="#f5f5f5")
        
        # Establish server connection
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # Creating a TCP socket
        try:
            # Connecting to the server using HOST and PORT variables
            self.client_socket.connect((HOST, PORT))
        except Exception as e:
            messagebox.showerror("Connection Error", f"Unable to connect to the server: {e}")
            root.destroy()  # Closing the application if the connection fails
        
        self.cart = []  # Initialize an empty cart
        self.main_window()  # Call the method to display the main window

    def send_request(self, request):
        """
        Send a request to the server and receive a response.
        Handles JSON encoding and decoding of data.
        """
        try:
            self.client_socket.send(json.dumps(request).encode())  # Sends request in JSON format
            response = self.client_socket.recv(4096)  # Receiving server response
            return json.loads(response.decode())  # Decodes and returns JSON response
        except Exception as e:
            messagebox.showerror("Communication Error", f"Error while communicating with server: {e}")
            return {"status": "error", "message": str(e)}

    def main_window(self):
        """
        Display the main product browsing window.
        Allows the user to view available products and add them to the cart.
        """
        # Clears any existing widgets
        self.clear_window()
        # Creating a label for available products
        tk.Label(self.root, text="Available Products", font=("Arial", 18, "bold"), bg="#f5f5f5", fg="#333333").pack(pady=20)

        # Sends request to view products
        response = self.send_request({"action": "view_products"})
        if response["status"] == "success":
            for product in response["products"]:
                # Creating a frame for each product
                frame = tk.Frame(self.root, bg="#ffffff", bd=2, relief="ridge")
                frame.pack(pady=10, padx=20, fill="x")
                
                # Create a label to display product details
                tk.Label(frame, text=f"{product['name']} - ${product['price']} (Stock: {product['stock']})", 
                         font=("Arial", 14), bg="#ffffff", fg="#333333").pack(side=tk.LEFT, padx=10)
                
                # Create a button to add the product to the cart
                tk.Button(frame, text="Add to Cart", command=lambda p=product: self.add_to_cart(p), 
                          bg="#4caf50", fg="#ffffff", font=("Arial", 12), padx=10).pack(side=tk.RIGHT)
        else:
            # Display an error message if products cannot be loaded
            tk.Label(self.root, text="Error loading products.", fg="red", font=("Arial", 14), bg="#f5f5f5").pack()

        # Create a button to view the cart
        tk.Button(self.root, text="View Cart", command=self.cart_window, font=("Arial", 14), 
                  bg="#2196f3", fg="#ffffff", padx=20, pady=5).pack(pady=20)

    def add_to_cart(self, product):
        """
        Prompt the user to add the product to the cart.
        Update quantity if the product already exists. Limit the cart to 5 unique products.
        """
        # Check if the cart already has 5 unique products
        if len(self.cart) >= 5 and not any(item['id'] == product['id'] for item in self.cart):  # not more than 5 products can be added to the cart
            messagebox.showinfo("Cart Limit", "You have reached the limit of 5 unique products.")
            return

        # Ask the user to enter the quantity
        quantity = simpledialog.askinteger("Quantity", f"Enter quantity for {product['name']}:", minvalue=1)  # the product only gets added once and quantity changes
        if quantity:
            # Check if the product is already in the cart
            for item in self.cart:
                if item['id'] == product['id']:
                    item['quantity'] += quantity  # Update the quantity
                    messagebox.showinfo("Add to Cart", f"Updated quantity for {product['name']}.")
                    return

            # Add new product to the cart
            self.cart.append({"id": product['id'], "name": product['name'], "quantity": quantity, "price": product['price']})
            messagebox.showinfo("Add to Cart", f"{product['name']} added to the cart.")

    def cart_window(self):
        """
        Display the cart management window.
        Allows the user to view, remove items, and proceed to checkout.
        """
        # Clears existing widgets
        self.clear_window()
        # Creating a label for the cart
        tk.Label(self.root, text="Your Cart", font=("Arial", 18, "bold"), bg="#f5f5f5", fg="#333333").pack(pady=20)

        # Display cart items
        if self.cart:
            for item in self.cart:
                # Create a frame for each cart item
                frame = tk.Frame(self.root, bg="#ffffff", bd=2, relief="ridge")
                frame.pack(pady=10, padx=20, fill="x")

                # Create a label to display item details
                tk.Label(frame, text=f"{item['name']} x{item['quantity']} - ${item['quantity'] * item['price']:.2f}",
                         font=("Arial", 14), bg="#ffffff", fg="#333333").pack(side=tk.LEFT, padx=10)

                # Create a button to remove the item from the cart
                tk.Button(frame, text="Remove", command=lambda i=item: self.remove_from_cart(i),
                          bg="#f44336", fg="#ffffff", font=("Arial", 12), padx=10).pack(side=tk.RIGHT)

            # Create a button to proceed to checkout
            tk.Button(self.root, text="Checkout", command=self.checkout_window, font=("Arial", 14), 
                      bg="#4caf50", fg="#ffffff", padx=20, pady=5).pack(pady=20)
        else:
            # Display a message if the cart is empty
            tk.Label(self.root, text="Your cart is empty.", font=("Arial", 14), fg="red", bg="#f5f5f5").pack()

        # Create a button to go back to the product browsing window
        tk.Button(self.root, text="Back to Products", command=self.main_window, font=("Arial", 14), 
                  bg="#2196f3", fg="#ffffff", padx=20, pady=5).pack(pady=20)

    def remove_from_cart(self, item):
        """
        Remove an item from the cart and refresh the cart view.
        If the quantity is more than 1, prompt the user to specify how many to remove.
        """
        # If the quantity is greater than 1, ask how many to remove
        if item['quantity'] > 1:
            quantity_to_remove = simpledialog.askinteger("Remove Quantity", f"How many {item['name']} do you want to remove?", minvalue=1, maxvalue=item['quantity'])
            if quantity_to_remove:
                # Update the quantity or remove the item entirely if quantity reaches 0
                if quantity_to_remove < item['quantity']:
                    item['quantity'] -= quantity_to_remove
                    messagebox.showinfo("Remove from Cart", f"Removed {quantity_to_remove} {item['name']} from the cart.")
                else:
                    self.cart = [i for i in self.cart if i['id'] != item['id']]
                    messagebox.showinfo("Remove from Cart", f"Removed {item['name']} from the cart.")
        else:
            # If the quantity is 1, just remove the item
            self.cart = [i for i in self.cart if i['id'] != item['id']]
            messagebox.showinfo("Remove from Cart", f"Removed {item['name']} from the cart.")
        
        self.cart_window()  # Refresh the cart window

    def checkout_window(self):
        """
        Display the checkout confirmation window with selectable payment methods.
        """
        # Clears the widgets
        self.clear_window()
        # Create a label for the checkout window
        tk.Label(self.root, text="Checkout", font=("Arial", 18, "bold"), bg="#f5f5f5", fg="#333333").pack(pady=20)

        # Calculate the total cost
        total_cost = sum(item['quantity'] * item['price'] for item in self.cart)
        tk.Label(self.root, text=f"Total Cost: ${total_cost:.2f}", font=("Arial", 16), fg="green", bg="#f5f5f5").pack(pady=10)

        # Create buttons for selecting payment method
        payment_button_frame = tk.Frame(self.root, bg="#f5f5f5")
        payment_button_frame.pack(pady=20)

        def process_payment(method):
            """Handle the payment method selection."""
            if method == 'cash':
                self.process_cash_payment()
            elif method in ['credit', 'debit']:
                self.ask_for_card_details(method)
            else:
                messagebox.showerror("Invalid Payment Method", "Please select a valid payment method.")

        # Creating buttons for payment methods
        tk.Button(payment_button_frame, text="Credit Card", command=lambda: process_payment('credit'), 
                  bg="#4caf50", fg="#ffffff", font=("Arial", 14), padx=20).pack(side=tk.LEFT, padx=10)
        tk.Button(payment_button_frame, text="Debit Card", command=lambda: process_payment('debit'), 
                  bg="#2196f3", fg="#ffffff", font=("Arial", 14), padx=20).pack(side=tk.LEFT, padx=10)
        tk.Button(payment_button_frame, text="Cash", command=lambda: process_payment('cash'), 
                  bg="#f44336", fg="#ffffff", font=("Arial", 14), padx=20).pack(side=tk.LEFT, padx=10)

        # Create a button to go back to the product browsing window
        tk.Button(self.root, text="Back to Products", command=self.main_window, font=("Arial", 14), 
                  bg="#2196f3", fg="#ffffff", padx=20, pady=5).pack(pady=20)

    def ask_for_card_details(self, method):
        """
        Prompt the user to enter card details for credit/debit card payment.
        """
        # Ask for card number
        card_number = simpledialog.askstring("Card Number", "Enter Card Number (8 digits):")
        while len(card_number) != 8 or not card_number.isdigit():
            messagebox.showerror("Invalid Card Number", "Card number must be 8 digits.")
            card_number = simpledialog.askstring("Card Number", "Enter Card Number (8 digits):")

        # Ask for expiry date
        expiry_date = simpledialog.askstring("Expiry Date", "Enter Expiry Date (MM/YY):")

        # Ask for security code
        security_code = simpledialog.askstring("Security Code", "Enter Security Code (3 digits):")
        while len(security_code) != 3 or not security_code.isdigit():
            messagebox.showerror("Invalid Security Code", "Security code must be 3 digits.")
            security_code = simpledialog.askstring("Security Code", "Enter Security Code (3 digits):")

        # After collecting the details, show the checkout message
        messagebox.showinfo("Checkout", f"Checkout successful with {method.capitalize()} card.")
        self.clear_cart_and_back_to_products()

    def process_cash_payment(self):
        """
        Handle the process for cash payments, including asking for card details.
        """
        # Ask for card number, expiry date, and security code for cash payment
        card_number = simpledialog.askstring("Card Number", "Enter Card Number (8 digits):")
        while len(card_number) != 8 or not card_number.isdigit():
            messagebox.showerror("Invalid Card Number", "Card number must be 8 digits.")
            card_number = simpledialog.askstring("Card Number", "Enter Card Number (8 digits):")

        expiry_date = simpledialog.askstring("Expiry Date", "Enter Expiry Date (MM/YY):")
        security_code = simpledialog.askstring("Security Code", "Enter Security Code (3 digits):")
        while len(security_code) != 3 or not security_code.isdigit():
            messagebox.showerror("Invalid Security Code", "Security code must be 3 digits.")
            security_code = simpledialog.askstring("Security Code", "Enter Security Code (3 digits):")

        messagebox.showinfo("Checkout", "Checkout successful with Cash.")
        self.clear_cart_and_back_to_products()

    def clear_cart_and_back_to_products(self):
        """
        Clear the cart after checkout and go back to the product selection window.
        """
        self.cart = []  # Clear the cart
        self.main_window()  # Go back to the product browsing window

    def clear_window(self):
        """
        Clear all widgets from the window.
        """
        # Iterates through all child widgets of the root window
        for widget in self.root.winfo_children():
            widget.destroy()  # Clears the window by destroying each widget

    def on_close(self):
        """
        Handle application closing.
        """
        # Send a request to the server to indicate that the client is exiting
        self.send_request({"action": "exit"})
        self.client_socket.close()  # Close the client socket connection
        self.root.destroy()  # Destroy the application window

# Start the application
if __name__ == "__main__":
    root = tk.Tk()  # Create the main application window
    app = VendingMachineClient(root)  # Creating the VendingMachineClient with the main window
    root.protocol("WM_DELETE_WINDOW", app.on_close)  # Set the protocol for the window close event to call on_close
    root.mainloop()  # Start the Tkinter event loop