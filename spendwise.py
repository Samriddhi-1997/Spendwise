import sqlite3
from datetime import datetime
from typing import List, Dict, Optional
import matplotlib.pyplot as plt
import pandas as pd
from tabulate import tabulate

class SpendWise:
    def __init__(self, db_name: str = "spendwise.db"):
        """Initialize the database connection"""
        self.conn = sqlite3.connect(db_name)
        self._create_tables()
        
    def _create_tables(self):
        """Create necessary tables if they don't exist"""
        with self.conn:
            self.conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                date TEXT NOT NULL
            )""")
            
            self.conn.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                category TEXT PRIMARY KEY,
                amount REAL NOT NULL
            )""")

    def add_expense(self, amount: float, category: str, description: str = "") -> None:
        """Add a new expense record"""
        current_date = datetime.now().strftime("%Y-%m-%d")
        with self.conn:
            self.conn.execute(
                "INSERT INTO expenses (amount, category, description, date) VALUES (?, ?, ?, ?)",
                (amount, category, description, current_date)
            )

    def set_budget(self, category: str, amount: float) -> None:
        """Set budget for a specific category"""
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO budgets (category, amount) VALUES (?, ?)",
                (category, amount)
            )

    def get_expenses(
        self, 
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        category: Optional[str] = None,
        min_amount: Optional[float] = None,
        max_amount: Optional[float] = None,
        sort_by: Optional[str] = None,
        descending: bool = False
    ) -> List[Dict]:
        """Retrieve expenses with optional filtering and sorting"""
        query = "SELECT * FROM expenses"
        conditions = []
        params = []
        
        if start_date:
            conditions.append("date >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("date <= ?")
            params.append(end_date)
        if category:
            conditions.append("category = ?")
            params.append(category)
        if min_amount:
            conditions.append("amount >= ?")
            params.append(min_amount)
        if max_amount:
            conditions.append("amount <= ?")
            params.append(max_amount)
            
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
            
        if sort_by:
            query += f" ORDER BY {sort_by}"
            if descending:
                query += " DESC"
                
        cursor = self.conn.execute(query, params)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def generate_monthly_report(self, year: int, month: int) -> pd.DataFrame:
        """Generate monthly expense report"""
        start_date = f"{year}-{month:02d}-01"
        next_month = month + 1 if month < 12 else 1
        next_year = year + 1 if month == 12 else year
        end_date = f"{next_year}-{next_month:02d}-01"
        
        expenses = self.get_expenses(start_date=start_date, end_date=end_date)
        df = pd.DataFrame(expenses)
        
        if not df.empty:
            df['date'] = pd.to_datetime(df['date'])
            df['day'] = df['date'].dt.day
            df = df.drop(columns=['id', 'date'])
            return df
        return pd.DataFrame()

    def generate_category_report(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """Generate category-wise expense summary"""
        query = """
        SELECT category, SUM(amount) as total_amount, COUNT(*) as count
        FROM expenses
        """
        params = []
        
        conditions = []
        if start_date:
            conditions.append("date >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("date <= ?")
            params.append(end_date)
            
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
            
        query += " GROUP BY category"
        
        cursor = self.conn.execute(query, params)
        columns = [column[0] for column in cursor.description]
        data = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        # Include budget information
        for item in data:
            budget = self.conn.execute(
                "SELECT amount FROM budgets WHERE category = ?",
                (item['category'],)
            ).fetchone()
            item['budget'] = budget[0] if budget else None
            if item['budget']:
                item['remaining'] = item['budget'] - item['total_amount']
                
        return pd.DataFrame(data)

    def plot_spending_trends(self, months: int = 6) -> None:
        """Visualize spending trends"""
        end_date = datetime.now().strftime("%Y-%m-%d")
        start_date = (datetime.now() - pd.DateOffset(months=months)).strftime("%Y-%m-%d")
        
        df = self.generate_category_report(start_date, end_date)
        if not df.empty:
            df.plot(kind='bar', x='category', y='total_amount')
            plt.title(f"Spending Trends (Last {months} Months)")
            plt.ylabel("Total Amount")
            plt.xlabel("Category")
            plt.tight_layout()
            plt.show()
            
    def export_to_csv(self, filename: str = "expenses_report.csv") -> None:
        """Export expense data to CSV"""
        expenses = self.get_expenses()
        df = pd.DataFrame(expenses)
        df.to_csv(filename, index=False)

def main():
    print("starting spendwise")
    """Command Line Interface"""
    analyzer = SpendWise()
    
    while True:
        print("\nSpendWise - Personal Expense Analyzer")
        print("1. Add New Expense")
        print("2. Set Budget")
        print("3. View Expenses")
        print("4. Monthly Report")
        print("5. Category Report")
        print("6. View Spending Trends")
        print("7. Export Data")
        print("8. Exit")
        
        choice = input("Enter your choice (1-8): ")
        
        try:
            if choice == "1":
                amount = float(input("Enter amount: "))
                category = input("Enter category: ")
                description = input("Enter description (optional): ")
                analyzer.add_expense(amount, category, description)
                print("Expense added successfully!")
                
            elif choice == "2":
                category = input("Enter category: ")
                amount = float(input("Enter budget amount: "))
                analyzer.set_budget(category, amount)
                print("Budget set successfully!")
                
            elif choice == "3":
                print("\nFilter Options:")
                print("1. View all")
                print("2. Filter by date range")
                print("3. Filter by category")
                print("4. Filter by amount range")
                
                filter_choice = input("Select filter option (1-4): ")
                
                filters = {}
                if filter_choice == "2":
                    start = input("Enter start date (YYYY-MM-DD): ")
                    end = input("Enter end date (YYYY-MM-DD): ")
                    filters.update({"start_date": start, "end_date": end})
                elif filter_choice == "3":
                    category = input("Enter category: ")
                    filters["category"] = category
                elif filter_choice == "4":
                    min_amt = float(input("Enter minimum amount: "))
                    max_amt = float(input("Enter maximum amount: "))
                    filters.update({"min_amount": min_amt, "max_amount": max_amt})
                    
                expenses = analyzer.get_expenses(**filters)
                print(tabulate(expenses, headers="keys", tablefmt="grid"))
                
            elif choice == "4":
                year = int(input("Enter year: "))
                month = int(input("Enter month (1-12): "))
                report = analyzer.generate_monthly_report(year, month)
                print("\nMonthly Expense Report:")
                print(tabulate(report, headers="keys", tablefmt="grid"))
                
            elif choice == "5":
                print("\nCategory Report Options:")
                print("1. All time")
                print("2. Specific date range")
                
                report_choice = input("Select option (1-2): ")
                
                if report_choice == "2":
                    start = input("Enter start date (YYYY-MM-DD): ")
                    end = input("Enter end date (YYYY-MM-DD): ")
                    report = analyzer.generate_category_report(start, end)
                else:
                    report = analyzer.generate_category_report()
                    
                print("\nCategory-wise Expense Summary:")
                print(tabulate(report, headers="keys", tablefmt="grid"))
                
            elif choice == "6":
                months = int(input("Enter number of months to analyze (1-12): "))
                analyzer.plot_spending_trends(months)
                
            elif choice == "7":
                filename = input("Enter filename (default: expenses_report.csv): ") or "expenses_report.csv"
                analyzer.export_to_csv(filename)
                print(f"Data exported to {filename}")
                
            elif choice == "8":
                print("Exiting SpendWise...")
                break
                
            else:
                print("Invalid choice. Please try again.")
                
        except ValueError as e:
            print(f"Error: {e}. Please enter valid data.")
        except Exception as e:
            print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
