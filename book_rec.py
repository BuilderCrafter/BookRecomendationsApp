# import
import pandas as pd
import numpy as np

# load ratings
ratings = pd.read_csv('backend/database/data_seeder/BX-Book-Ratings.csv', encoding='cp1251', sep=';') # User-ID, Book ISBN, rating
ratings = ratings[ratings['Book-Rating']!=0] # Same as above, just select books with a rating

# load books
books = pd.read_csv('backend/database/data_seeder/BX-Books.csv', encoding='cp1251', sep=';', on_bad_lines='skip', low_memory=False) # Book information: ISBN, Book-Title, Book-Author, YOP, Publisher, Img-S, Img-M, Img-L

#users_ratigs = pd.merge(ratings, users, on=['User-ID'])
dataset = pd.merge(ratings, books, on=['ISBN']) # books DF with User-ID and Book-Rating column added
dataset_lowercase=dataset.apply(lambda x: x.str.lower() if(x.dtype == 'object') else x) # Lowercase all strings

tolkien_readers = dataset_lowercase['User-ID'][(dataset_lowercase['Book-Title']=='the fellowship of the ring (the lord of the rings, part 1)') & (dataset_lowercase['Book-Author'].str.contains("tolkien"))] # Find all User-ID of people who reviewed tolkien books AND the fellowship of the ring
tolkien_readers = tolkien_readers.tolist() # Transform Series to list
tolkien_readers = np.unique(tolkien_readers) # Find all unique User-ID (remove duplicates)

# final dataset
books_of_tolkien_readers = dataset_lowercase[(dataset_lowercase['User-ID'].isin(tolkien_readers))] # Get data for all tolkien readers (including the reviews of tolkien books)

# Number of ratings per other books in dataset
number_of_rating_per_book = books_of_tolkien_readers.groupby(['Book-Title']).agg('count').reset_index() # Get how many ratings each book has. Also keep track of how many editions of the book exist (different ISBN, different publishers,...)

#select only books which have actually higher number of ratings than threshold
books_to_compare = number_of_rating_per_book['Book-Title'][number_of_rating_per_book['User-ID'] >= 8]
books_to_compare = books_to_compare.tolist()

ratings_data_raw = books_of_tolkien_readers[['User-ID', 'Book-Rating', 'Book-Title']][books_of_tolkien_readers['Book-Title'].isin(books_to_compare)] # Get data for all the books that have a higher threshold than 8

# group by User and Book and compute mean
ratings_data_raw_nodup = ratings_data_raw.groupby(['User-ID', 'Book-Title'])['Book-Rating'].mean() # Calculate the mean rating for all books that have a higher threshold than 8

# reset index to see User-ID in every row
ratings_data_raw_nodup = ratings_data_raw_nodup.to_frame().reset_index() # Everything was meshed in the series, this split the fields (User-ID, Book-Title, Book-Rating)

dataset_for_corr = ratings_data_raw_nodup.pivot(index='User-ID', columns='Book-Title', values='Book-Rating') # Create a new table with User-ID for Row, Book-Titles for columns and Book-Ratings for cell values

LoR_list = ['the fellowship of the ring (the lord of the rings, part 1)']

result_list = []
worst_list = []

# for each of the trilogy book compute:
for LoR_book in LoR_list:
    
    # Take out the Lord of the Rings selected book from correlation dataframe
    dataset_of_other_books = dataset_for_corr.copy(deep=False)
    dataset_of_other_books.drop([LoR_book], axis=1, inplace=True)
      
    # empty lists
    book_titles = []
    correlations = []
    avgrating = []

    # corr computation
    for book_title in list(dataset_of_other_books.columns.values):
        book_titles.append(book_title)
        correlations.append(dataset_for_corr[LoR_book].corr(dataset_of_other_books[book_title]))
        # tab=(ratings_data_raw[ratings_data_raw['Book-Title']==book_title].groupby(ratings_data_raw['Book-Title']).mean()) Causing an error, Pandax 2.x attempts to aggregate all columns; that includes the string column 'Book-Title', which triggers the “could not convert string '1984…' to numeric” error.
        tab = (ratings_data_raw.loc[ratings_data_raw['Book-Title'].eq(book_title), ['Book-Title', 'Book-Rating']].groupby('Book-Title', as_index=False)['Book-Rating'].mean())
        avgrating.append(tab['Book-Rating'].min()) # I think here he wants the worse case, worst possible rating for this book. But the book only has one rating so Im confused

    # final dataframe of all correlation of each book   
    corr_fellowship = pd.DataFrame(list(zip(book_titles, correlations, avgrating)), columns=['book','corr','avg_rating'])
    corr_fellowship.head()

    # top 10 books with highest corr
    result_list.append(corr_fellowship.sort_values('corr', ascending = False).head(10))
    
    #worst 10 books
    worst_list.append(corr_fellowship.sort_values('corr', ascending = False).tail(10))
    
print("Correlation for book:", LoR_list[0])
#print("Average rating of LOR:", ratings_data_raw[ratings_data_raw['Book-Title']=='the fellowship of the ring (the lord of the rings, part 1'].groupby(ratings_data_raw['Book-Title']).mean())
rslt = result_list[0]
print("Top 10 books:")
print(rslt)
print("Worst 10 books:")
print(worst_list[0])