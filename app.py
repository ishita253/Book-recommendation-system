from flask import Flask, render_template, request, jsonify
import pandas as pd
import re

app = Flask(__name__)

# Load the dataset once
books = pd.read_csv("books.csv")
books.fillna("", inplace=True)  # Fill any missing values

# Extract unique genres from the dataset
unique_genres = books['genre'].str.split(',').explode().str.strip().unique()

# Add normalized columns for fuzzy matching
def normalize(text):
    return re.sub(r'[^\w\s]', '', text.lower())

books['author_clean'] = books['author'].apply(normalize)
books['genre_clean'] = books['genre'].str.lower()

def get_recommendations(genre, author, rating):
    genre = genre.lower()
    author = normalize(author)

    if rating.strip() != "":
        try:
            rating = float(rating)
            filtered = books[
                (books['genre_clean'].str.contains(genre)) &
                (books['author_clean'].str.contains(author)) &
                (books['rating'].astype(float) >= rating)
            ]
        except ValueError:
            filtered = books[
                (books['genre_clean'].str.contains(genre)) &
                (books['author_clean'].str.contains(author))
            ]
    else:
        filtered = books[
            (books['genre_clean'].str.contains(genre)) &
            (books['author_clean'].str.contains(author))
        ]

    return filtered.to_dict(orient='records')

@app.route('/')
def home():
    return render_template('index.html', genres=unique_genres)

@app.route('/recommend', methods=['POST'])
def recommend():
    genre = request.form.get('genre', '')
    author = request.form.get('author', '')
    rating = request.form.get('rating', '')

    results = get_recommendations(genre, author, rating)

    # Add image URLs using Open Library covers API
    for book in results:
        isbn = str(book.get('isbn', '')).strip()
        if isbn:
            book['image_url'] = f"https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg"
        else:
            book['image_url'] = "/static/default_cover.jpg"  # fallback image

    return render_template('recommendations.html', results=results)

# ✅ AJAX route must be outside any other function
@app.route('/suggest_authors')
def suggest_authors():
    term = request.args.get('term', '').lower()
    suggestions = books[books['author_clean'].str.contains(term)]['author'].drop_duplicates().tolist()
    return jsonify(suggestions)

if __name__ == '__main__':
    app.run(debug=True)
