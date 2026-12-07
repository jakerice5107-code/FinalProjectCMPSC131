"""
FinTrack — Personal Budget & Expense Tracker
CMPSC 131 Final Project — Starter Code

Fill in the TODOs. Do not import the csv module — parse lines yourself
with string methods, per the spec.
"""

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class Transaction:
    """Represents a single financial transaction."""

    def __init__(self, date: str, description: str, category: str, amount: float):
        self.date = date                # "MM/DD/YYYY"
        self.description = description
        self.category = category
        self.amount = amount

    def to_line(self) -> str:
        """Return this transaction formatted back into a data-file line."""
        return f"{self.date},{self.description},{self.category},{self.amount}"

    def __str__(self) -> str:
        sign = "-" if self.amount < 0 else "+"
        return f"{self.date} | {self.description} | {self.category} | {sign}${abs(self.amount):.2f}"


class BudgetTracker:
    """Holds all transactions and budget limits, and performs analysis."""

    def __init__(self):
        self.transactions = []      # list of Transaction objects
        self.budget_limits = {}     # category (str) -> monthly limit (float)

    # ---------- Loading data ----------

    def load_from_file(self, filename: str) -> None:
        """Parse a comma-separated transaction file into Transaction objects."""
        with open(filename, "r") as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue

                line_parts = line.split(",")

                date = line_parts[0].strip()
                description = line_parts[1].strip()
                category = line_parts[2].strip()
                amount = float(line_parts[3].strip())

                transaction = Transaction(date, description, category, amount)
                self.transactions.append(transaction)


    def add_transaction(self, date: str, description: str, category: str, amount: float) -> None:
        """Create and store a new Transaction."""
        transaction = Transaction(date, description, category, amount)
        self.transactions.append(transaction)

    # ---------- Category summary (dictionaries) ----------

    def category_totals(self) -> dict:
        """Return a dict of category -> total amount spent (negative = expense)."""
        totals = {}
        for transaction in self.transactions:
            category = transaction.category
            amount = transaction.amount

            if category not in totals:
                totals[category] = 0.0
            totals[category] += amount
        return totals

    def set_budget_limit(self, category: str, limit: float) -> None:
        """Set/update the monthly budget limit for a category."""
        self.budget_limits[category] = float(limit)

    def print_category_summary(self) -> None:
        """Print each category's total and flag categories over budget."""
        totals = self.category_totals()
        for category, total in totals.items():
            limit = self.budget_limits.get(category, None)
            if limit is not None and total > limit:
                print(f"{category}: ${total:.2f} (Over Budget)")
            else:
                print(f"{category}: ${total:.2f}")

    # ---------- Monthly matrix (2D lists) ----------

    def build_monthly_matrix(self) -> tuple:
        """
        Build a 2D list: rows = sorted unique categories, columns = months 1-12.
        Returns (categories_list, matrix) where matrix[i][j] is the total
        for categories_list[i] in month j+1.
        """
        categories_list = []
        for transaction in self.transactions:
            if transaction.category not in categories_list:
                categories_list.append(transaction.category)

        categories_list.sort()

        matrix = []
        for category in categories_list:
            row = [0.0] * 12
            for transaction in self.transactions:
                if transaction.category == category:
                    month = int(transaction.date.split("/")[0])
                    row[month - 1] += transaction.amount
            matrix.append(row)

        return (categories_list, matrix)

    def print_monthly_matrix(self) -> None:
        """Print the monthly matrix as an aligned table with month headers."""
        categories_list, matrix = self.build_monthly_matrix()

        header = "Category"
        for month in MONTHS:
            header = header + "   " + month
        print(header)

        for i in range(len(categories_list)):
            line = categories_list[i]
            for j in range(12):
                amount = round(matrix[i][j], 2)
                line = line + "   " + str(amount)
            print(line)

    # ---------- Two-pointer refund matching ----------

    def _amount_key(self, transaction: Transaction) -> float:
        return transaction.amount

    def find_refund_matches(self) -> list:
        """
        Sort a COPY of self.transactions by amount, then use the two-pointer
        technique (one pointer at each end of the sorted list) to find pairs
        whose amounts sum to approximately 0 (a purchase and its refund).

        Do NOT use a nested loop / brute-force all-pairs search here.
        Return a list of (Transaction, Transaction) tuples.
        """
        transactions_copy = list(self.transactions)
        transactions_copy.sort(key=self._amount_key)

        matches = []
        left = 0
        right = len(transactions_copy) - 1

        while left < right:
            left_transaction = transactions_copy[left]
            right_transaction = transactions_copy[right]
            total = left_transaction.amount + right_transaction.amount

            if abs(total) < 0.01:
                matches.append((left_transaction, right_transaction))
                left += 1
                right -= 1
            elif total < 0:
                left += 1
            else:
                right -= 1

        return matches

    # ---------- Recursive binary search by date ----------

    def helper_date(self, date_str: str) -> tuple:
        parts = date_str.split("/")
        month = int(parts[0])
        day = int(parts[1])
        year = int(parts[2])
        return (year, month, day)

    def binary_search_by_date(self, sorted_transactions: list, target_date: str, low: int, high: int) -> list:
        if low > high:
            return []

        mid = (low + high) // 2
        mid_date = self.helper_date(sorted_transactions[mid].date)

        target_date_tuple = self.helper_date(target_date)

        if mid_date == target_date_tuple:

            results = [sorted_transactions[mid]]

            i = mid - 1
            while i >= 0 and self.helper_date(sorted_transactions[i].date) == target_date_tuple:
                results.append(sorted_transactions[i])
                i -= 1

            i = mid + 1
            while i < len(sorted_transactions) and self.helper_date(sorted_transactions[i].date) == target_date_tuple:
                results.append(sorted_transactions[i])
                i += 1
            return results
        
        elif mid_date < target_date_tuple:
            return self.binary_search_by_date(sorted_transactions, target_date, mid + 1, high)
        
        else:
            return self.binary_search_by_date(sorted_transactions, target_date, low, mid - 1)

    def find_transactions_by_date(self, target_date: str) -> list:
        """
        Sort a COPY of self.transactions by date, then use a recursive
        binary search to locate transactions on target_date.
        Return a list of matching Transaction objects (there may be more
        than one on the same date).
        """
        sorted_transactions = list(self.transactions)
        sorted_transactions.sort(key=lambda t: self.helper_date(t.date))
        target_date_tuple = self.helper_date(target_date)
        return self.binary_search_by_date(sorted_transactions, target_date, 0, len(sorted_transactions) - 1)
        

    # ---------- Export / save / load ----------

    def export_report(self, filename: str) -> None:
        """Write the category summary and monthly matrix to a text file."""
        categories_list, matrix = self.build_monthly_matrix()

        with open(filename, "w") as file:
            file.write("Category Summary:\n")
            totals = self.category_totals()
            for category, total in totals.items():
                limit = self.budget_limits.get(category, None)
                if limit is not None and total > limit:
                    file.write(f"{category}: ${total:.2f} (Over Budget)\n")
                else:
                    file.write(f"{category}: ${total:.2f}\n")

            file.write("\nMonthly Matrix:\n")
            header = "Category"
            for month in MONTHS:
                header += "   " + month
            file.write(header + "\n")

            for i in range(len(categories_list)):
                line = categories_list[i]
                for j in range(12):
                    amount = round(matrix[i][j], 2)
                    line += "   " + str(amount)
                file.write(line + "\n")
        

    def save_session(self, filename: str) -> None:
        """Write all transactions and budget limits to a save file."""
        with open(filename, "w") as file:
            for categories, limit in self.budget_limits.items():
                file.write(f"LIMIT,{categories},{limit}\n")

            for transaction in self.transactions:
                line = transaction.to_line()
                file.write(line + "\n") 
        

    def load_session(self, filename: str) -> None:
        """Load transactions and budget limits from a save file."""
        self.transactions = []
        self.budget_limits = {}

        with open(filename, "r") as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue

                if line.startswith("LIMIT,"):
                    parts = line.split(",")
                    category = parts[1].strip()
                    limit = float(parts[2].strip())
                    self.budget_limits[category] = limit
                
                else:
                    parts = line.split(",")
                    date = parts[0].strip()
                    description = parts[1].strip()
                    category = parts[2].strip()
                    amount = float(parts[3].strip())
                    transaction = Transaction(date, description, category, amount)
                    self.transactions.append(transaction)
        

def get_valid_amount(prompt: str) -> float:
    """Repeatedly prompt until the user enters a valid float (indefinite loop)."""
    while True:
        user_input = input(prompt)
        try:
            amount = float(user_input)
            return amount
        except ValueError:
            print("Invalid input. Please enter a valid number.")


def main() -> None:
    tracker = BudgetTracker()

    while True:
        print("\n===== FinTrack Menu =====")
        print("1. Load transactions from file")
        print("2. View all transactions")
        print("3. Add a new transaction")
        print("4. Category summary")
        print("5. Monthly spending matrix")
        print("6. Set a budget limit")
        print("7. Find refund/purchase matches")
        print("8. Search for a transaction by date")
        print("9. Export report to file")
        print("10. Save session")
        print("11. Load session")
        print("12. Quit")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            filename = input("Enter the filename to load transactions from: ")
            tracker.load_from_file(filename)
            print(f"Transactions loaded from {filename}.")
        elif choice == "2":
            for transaction in tracker.transactions:
                print(transaction)
        elif choice == "3":
            date = input("Enter the date (MM/DD/YYYY): ")
            description = input("Enter the description: ")
            category = input("Enter the category: ")
            amount = get_valid_amount("Enter the amount (negative for expenses, positive for income): ")
            tracker.add_transaction(date, description, category, amount)
            print("Transaction added.")
        elif choice == "4":
            tracker.print_category_summary()
        elif choice == "5":
            tracker.print_monthly_matrix()
        elif choice == "6": 
            category = input("Enter the category to set a budget limit for: ")
            limit = get_valid_amount("Enter the monthly budget limit: ")
            tracker.set_budget_limit(category, limit)
            print(f"Budget limit for {category} set to ${limit:.2f}.")
        elif choice == "7":
            matches = tracker.find_refund_matches()
            if matches:
                print("Refund/Purchase Matches:")
                for purchase, refund in matches:
                    print(f"Purchase: {purchase}")
                    print(f"Refund:   {refund}")
                    print("---")
            else:
                print("No refund/purchase matches found.")
        elif choice == "8":
            date = input("Enter the date to search for (MM/DD/YYYY): ")
            transactions_on_date = tracker.find_transactions_by_date(date)
            if transactions_on_date:
                print(f"Transactions on {date}:")
                for transaction in transactions_on_date:
                    print(transaction)
            else:
                print(f"No transactions found on {date}.")
        elif choice == "9":
            filename = input("Enter the filename to export the report to: ")
            tracker.export_report(filename)
            print(f"Report exported to {filename}.")
        elif choice == "10":
            filename = input("Enter the filename to save the session to: ")
            tracker.save_session(filename)
            print(f"Session saved to {filename}.")
        elif choice == "11":
            filename = input("Enter the filename to load the session from: ")
            tracker.load_session(filename)
            print(f"Session loaded from {filename}.")
        elif choice == "12":
            print("Goodbye!")
            break
        else:
            print("Invalid input, please choose a valid input")

if __name__ == "__main__":
    main()
