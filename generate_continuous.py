import sqlite3, time, os, sys

def main():
    db_path = r'C:/Users/geo/OneDrive/Documents/clubturistic.md/clubturistic.md/clubturistic.db'
    # The path seems duplicate; correct path:
    db_path = r'C:/Users/geo/OneDrive/Documents/clubturistic.md/clubturistic.db'
    count = int(os.getenv('COUNT', '5'))
    while True:
        # call generate_batch script via subprocess
        os.system(f'python C:/Users/geo/OneDrive/Documents/clubturistic.md/generate_batch_recur.py')
        time.sleep(30)  # wait 30 seconds before next batch

if __name__ == '__main__':
    main()
