from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

# --- Login route ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Simple check (replace with real authentication later)
        if username == 'admin' and password == '123':
            return redirect(url_for('register'))
        else:
            return "Invalid username or password"
    return render_template('login.html')

# --- Registration route ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        contact = request.form['contact']
        address = request.form['address']
        history = request.form['history']

        # Just print for now
        print(f"Name: {name}, Age: {age}, Gender: {gender}, Contact: {contact}, Address: {address}, History: {history}")

        return "Patient registered successfully!"
    return render_template('register.html')

# --- Home redirects to login ---
@app.route('/')
def home():
    return redirect(url_for('login'))

if __name__ == "__main__":
    app.run(debug=True)s