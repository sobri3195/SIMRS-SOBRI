import mysql.connector
from mysql.connector import Error
from config import DB_CONFIG

class Database:
    _instance = None
    _connection = None
    _pool = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Database, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if self._pool is None:
            try:
                self._pool = mysql.connector.pooling.MySQLConnectionPool(
                    pool_name="simrs_pool",
                    pool_size=5,
                    **DB_CONFIG
                )
            except Error as e:
                print(f"Error creating connection pool: {e}")
                raise

    def get_connection(self):
        try:
            if self._connection is None or not self._connection.is_connected():
                self._connection = self._pool.get_connection()
            return self._connection
        except Error as e:
            print(f"Error getting connection: {e}")
            raise

    def execute_query(self, query, params=None):
        connection = self.get_connection()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(query, params or ())
            if query.strip().upper().startswith('SELECT'):
                return cursor.fetchall()
            connection.commit()
            return True
        except Error as e:
            print(f"Error executing query: {e}")
            connection.rollback()
            raise
        finally:
            cursor.close()

    def execute_many(self, query, params_list):
        connection = self.get_connection()
        cursor = connection.cursor()
        try:
            cursor.executemany(query, params_list)
            connection.commit()
            return True
        except Error as e:
            print(f"Error executing multiple queries: {e}")
            connection.rollback()
            raise
        finally:
            cursor.close()

    def close(self):
        if self._connection and self._connection.is_connected():
            self._connection.close()
            self._connection = None

    def __del__(self):
        self.close() 