import pymysql
from decimal import Decimal

def connect():
    return pymysql.connect(
        host = "gateway01.ap-northeast-1.prod.aws.tidbcloud.com",
        user = "42pxBoX7qDan1gD.root",
        port =4000,
        password = "GAwOfqkjPL5qjxk9",
        database = "price_monitoring",
        cursorclass= pymysql.cursors.DictCursor,
        autocommit=True
)

# SETUP TABLES

def create_tables():
 
    conn = connect()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS PRODUCTS(
         ID INT PRIMARY KEY,
         TITLE VARCHAR(255) NOT NULL,
         CATEGORY VARCHAR(100))
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS PRICE_HISTORY(
         ID INT AUTO_INCREMENT PRIMARY KEY,
         PRODUCT_ID INT NOT NULL,
         PRICE DECIMAL(10,2) NOT NULL,
         CHECKED_AT DATETIME NOT NULL,
         FOREIGN KEY(PRODUCT_ID) REFERENCES PRODUCTS(ID))
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS ALERTS(
    ID INT AUTO_INCREMENT PRIMARY KEY,
    PRODUCT_ID INT NOT NULL,
    OLD_PRICE DECIMAL(10,2),
    NEW_PRICE DECIMAL(10,2),
    CHANGE_PCT DECIMAL(6,2),
    CREATED_AT DATETIME NOT NULL,
    PREVIOUS_HISTORY_ID INT,
    CURRENT_HISTORY_ID INT,
    UNIQUE KEY UNIQUE_PRICE_COMPARISON
    (PREVIOUS_HISTORY_ID , CURRENT_HISTORY_ID),
    FOREIGN KEY(PRODUCT_ID) REFERENCES PRODUCTS(ID),
    FOREIGN KEY(PREVIOUS_HISTORY_ID) REFERENCES PRICE_HISTORY(ID),
    FOREIGN KEY(CURRENT_HISTORY_ID) REFERENCES PRICE_HISTORY(ID)
    )
    """)
    
    cur.close()
    conn.close()

    print("All tables created Successfully")

# RUN QUERY

def run_query(sql,params= None):

    conn = connect()
    cur =  conn.cursor()

    cur.execute(sql, params)
    rows = cur.fetchall()

    cur.close()
    conn.close()

    for row in rows:
        for key in row:
            if isinstance(row[key], Decimal):
                row[key] = float(row[key])

    return rows

# DELETE ALL DATA

def delete_all_data():

    conn = connect()
    cur =  conn.cursor()

    cur.execute("DELETE FROM ALERTS")
    cur.execute("DELETE FROM PRICE_HISTORY")
    cur.execute("DELETE FROM PRODUCTS")

    cur.close()
    conn.close()

    print("All data deleted")

if __name__ == "__main__":
    create_tables()