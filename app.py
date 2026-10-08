from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "Hallo! Hier kommt bald mein Netzwerk-Dashboard."

if __name__ == "__main__":
    app.run(debug=True)