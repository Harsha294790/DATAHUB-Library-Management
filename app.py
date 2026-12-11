import os
from datetime import date, datetime, timedelta
from decimal import Decimal
from functools import wraps

import mysql.connector
from mysql.connector import Error
from flask import Flask, flash, redirect, render_template, request, url_for
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "defaultdb"),
    "ssl_ca": os.getenv("DB_SSL_CA", "ca.pem"),
    "ssl_verify_cert": True,
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def query(sql, params=(), one=False, commit=False):
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        if commit:
            conn.commit()
            return cur.lastrowid
        return cur.fetchone() if one else cur.fetchall()
    finally:
        cur.close()
        conn.close()

def scalar(sql, params=()):
    row = query(sql, params, one=True)
    return next(iter(row.values())) if row else 0

def init_db():
    """Create tables if they do not exist. Run schema.sql for the full schema and sample data."""
    conn = get_db()
    cur = conn.cursor()
    statements = [
        """CREATE TABLE IF NOT EXISTS categories (
            category_id INT AUTO_INCREMENT PRIMARY KEY,
            category_name VARCHAR(100) NOT NULL UNIQUE
        ) ENGINE=InnoDB""",
        """CREATE TABLE IF NOT EXISTS books (
            book_id INT AUTO_INCREMENT PRIMARY KEY,
            isbn VARCHAR(20) UNIQUE,
            title VARCHAR(180) NOT NULL,
            author VARCHAR(140) NOT NULL,
            publisher VARCHAR(140),
            publication_year SMALLINT,
            category_id INT,
            total_copies INT NOT NULL DEFAULT 1,
            available_copies INT NOT NULL DEFAULT 1,
            shelf_location VARCHAR(40),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT fk_book_category FOREIGN KEY (category_id)
              REFERENCES categories(category_id) ON DELETE SET NULL,
            CONSTRAINT chk_book_copies CHECK (total_copies >= 0 AND available_copies >= 0 AND available_copies <= total_copies)
        ) ENGINE=InnoDB""",
        """CREATE TABLE IF NOT EXISTS members (
            member_id INT AUTO_INCREMENT PRIMARY KEY,
            full_name VARCHAR(140) NOT NULL,
            email VARCHAR(160) NOT NULL UNIQUE,
            phone VARCHAR(20),
            address VARCHAR(255),
            joined_on DATE NOT NULL DEFAULT (CURRENT_DATE),
            status ENUM('Active','Inactive') NOT NULL DEFAULT 'Active'
        ) ENGINE=InnoDB""",
        """CREATE TABLE IF NOT EXISTS loans (
            loan_id INT AUTO_INCREMENT PRIMARY KEY,
            book_id INT NOT NULL,
            member_id INT NOT NULL,
            issue_date DATE NOT NULL,
            due_date DATE NOT NULL,
            return_date DATE NULL,
            status ENUM('Issued','Returned','Overdue') NOT NULL DEFAULT 'Issued',
            CONSTRAINT fk_loan_book FOREIGN KEY (book_id) REFERENCES books(book_id),
            CONSTRAINT fk_loan_member FOREIGN KEY (member_id) REFERENCES members(member_id),
            INDEX idx_loan_status_due (status, due_date),
            INDEX idx_loan_member (member_id),
            INDEX idx_loan_book (book_id)
        ) ENGINE=InnoDB""",
    ]
    try:
        for statement in statements:
            cur.execute(statement)
        conn.commit()
    finally:
        cur.close()
        conn.close()

@app.context_processor
def inject_globals():
    return {"today": date.today(), "due_default": date.today() + timedelta(days=14)}

@app.route("/")
def dashboard():
    stats = {
        "books": scalar("SELECT COUNT(*) FROM books"),
        "copies": scalar("SELECT COALESCE(SUM(total_copies),0) FROM books"),
        "available": scalar("SELECT COALESCE(SUM(available_copies),0) FROM books"),
        "members": scalar("SELECT COUNT(*) FROM members WHERE status='Active'"),
        "issued": scalar("SELECT COUNT(*) FROM loans WHERE return_date IS NULL"),
        "overdue": scalar("SELECT COUNT(*) FROM loans WHERE return_date IS NULL AND due_date < CURDATE()"),
    }
    recent = query("""SELECT l.loan_id,b.title,m.full_name,l.issue_date,l.due_date,l.status
                      FROM loans l JOIN books b ON b.book_id=l.book_id
                      JOIN members m ON m.member_id=l.member_id
                      ORDER BY l.loan_id DESC LIMIT 6""")
    popular = query("""SELECT b.book_id,b.title,b.author,COUNT(l.loan_id) AS borrow_count
                       FROM books b LEFT JOIN loans l ON l.book_id=b.book_id
                       GROUP BY b.book_id ORDER BY borrow_count DESC,b.title LIMIT 5""")
    return render_template("dashboard.html", stats=stats, recent=recent, popular=popular)

@app.route("/books")
def books():
    term = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    sql = """SELECT b.*,c.category_name FROM books b
             LEFT JOIN categories c ON c.category_id=b.category_id WHERE 1=1"""
    params = []
    if term:
        sql += " AND (b.title LIKE %s OR b.author LIKE %s OR b.isbn LIKE %s OR b.publisher LIKE %s)"
        like = f"%{term}%"
        params += [like, like, like, like]
    if category.isdigit():
        sql += " AND b.category_id=%s"
        params.append(int(category))
    sql += " ORDER BY b.title"
    rows = query(sql, tuple(params))
    cats = query("SELECT * FROM categories ORDER BY category_name")
    return render_template("books.html", books=rows, categories=cats, q=term, selected_category=category)

@app.route("/books/add", methods=["GET", "POST"])
def add_book():
    categories = query("SELECT * FROM categories ORDER BY category_name")
    if request.method == "POST":
        try:
            title = request.form["title"].strip()
            author = request.form["author"].strip()
            total = int(request.form.get("total_copies", 1))
            available = int(request.form.get("available_copies", total))
            year = request.form.get("publication_year") or None
            category_id = request.form.get("category_id") or None
            if not title or not author or total < 0 or available < 0 or available > total:
                raise ValueError("Enter a title, author and valid copy counts.")
            query("""INSERT INTO books(isbn,title,author,publisher,publication_year,category_id,
                      total_copies,available_copies,shelf_location)
                      VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                  (request.form.get("isbn") or None, title, author,
                   request.form.get("publisher") or None, year, category_id,
                   total, available, request.form.get("shelf_location") or None), commit=True)
            flash("Book added successfully.", "success")
            return redirect(url_for("books"))
        except (ValueError, Error) as e:
            flash(f"Could not add book: {e}", "error")
    return render_template("book_form.html", book=None, categories=categories, heading="Add a book")

@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
def edit_book(book_id):
    book = query("SELECT * FROM books WHERE book_id=%s", (book_id,), one=True)
    if not book:
        flash("Book not found.", "error")
        return redirect(url_for("books"))
    categories = query("SELECT * FROM categories ORDER BY category_name")
    if request.method == "POST":
        try:
            total = int(request.form.get("total_copies", 1))
            available = int(request.form.get("available_copies", 0))
            if total < 0 or available < 0 or available > total:
                raise ValueError("Available copies must be between zero and total copies.")
            query("""UPDATE books SET isbn=%s,title=%s,author=%s,publisher=%s,publication_year=%s,
                      category_id=%s,total_copies=%s,available_copies=%s,shelf_location=%s
                      WHERE book_id=%s""",
                  (request.form.get("isbn") or None, request.form["title"].strip(),
                   request.form["author"].strip(), request.form.get("publisher") or None,
                   request.form.get("publication_year") or None, request.form.get("category_id") or None,
                   total, available, request.form.get("shelf_location") or None, book_id), commit=True)
            flash("Book details updated.", "success")
            return redirect(url_for("books"))
        except (ValueError, Error) as e:
            flash(f"Could not update book: {e}", "error")
    return render_template("book_form.html", book=book, categories=categories, heading="Edit book")

@app.post("/books/<int:book_id>/delete")
def delete_book(book_id):
    try:
        active = scalar("SELECT COUNT(*) FROM loans WHERE book_id=%s AND return_date IS NULL", (book_id,))
        if active:
            flash("This book has active loans. Return them before deleting the book.", "error")
        else:
            query("DELETE FROM books WHERE book_id=%s", (book_id,), commit=True)
            flash("Book deleted.", "success")
    except Error as e:
        flash(f"Delete failed: {e}", "error")
    return redirect(url_for("books"))

@app.route("/members")
def members():
    term = request.args.get("q", "").strip()
    sql = "SELECT * FROM members WHERE 1=1"
    params = []
    if term:
        like = f"%{term}%"
        sql += " AND (full_name LIKE %s OR email LIKE %s OR phone LIKE %s)"
        params = [like, like, like]
    sql += " ORDER BY full_name"
    return render_template("members.html", members=query(sql, tuple(params)), q=term)

@app.route("/members/add", methods=["GET", "POST"])
def add_member():
    if request.method == "POST":
        try:
            query("""INSERT INTO members(full_name,email,phone,address,status)
                     VALUES(%s,%s,%s,%s,%s)""",
                  (request.form["full_name"].strip(), request.form["email"].strip(),
                   request.form.get("phone") or None, request.form.get("address") or None,
                   request.form.get("status", "Active")), commit=True)
            flash("Member registered successfully.", "success")
            return redirect(url_for("members"))
        except Error as e:
            flash(f"Could not register member: {e}", "error")
    return render_template("member_form.html", member=None, heading="Register member")

@app.route("/members/<int:member_id>/edit", methods=["GET", "POST"])
def edit_member(member_id):
    member = query("SELECT * FROM members WHERE member_id=%s", (member_id,), one=True)
    if not member:
        flash("Member not found.", "error")
        return redirect(url_for("members"))
    if request.method == "POST":
        try:
            query("""UPDATE members SET full_name=%s,email=%s,phone=%s,address=%s,status=%s
                     WHERE member_id=%s""",
                  (request.form["full_name"].strip(), request.form["email"].strip(),
                   request.form.get("phone") or None, request.form.get("address") or None,
                   request.form.get("status", "Active"), member_id), commit=True)
            flash("Member updated.", "success")
            return redirect(url_for("members"))
        except Error as e:
            flash(f"Update failed: {e}", "error")
    return render_template("member_form.html", member=member, heading="Edit member")

@app.post("/members/<int:member_id>/delete")
def delete_member(member_id):
    active = scalar("SELECT COUNT(*) FROM loans WHERE member_id=%s AND return_date IS NULL", (member_id,))
    if active:
        flash("This member has active loans. Return them before deleting the member.", "error")
    else:
        try:
            query("DELETE FROM members WHERE member_id=%s", (member_id,), commit=True)
            flash("Member deleted.", "success")
        except Error as e:
            flash(f"Delete failed: {e}", "error")
    return redirect(url_for("members"))

@app.route("/loans")
def loans():
    status = request.args.get("status", "")
    sql = """SELECT l.*,b.title,b.isbn,m.full_name,m.email,
             CASE WHEN l.return_date IS NULL AND l.due_date<CURDATE() THEN 'Overdue'
                  WHEN l.return_date IS NULL THEN 'Issued' ELSE 'Returned' END AS display_status
             FROM loans l JOIN books b ON b.book_id=l.book_id
             JOIN members m ON m.member_id=l.member_id WHERE 1=1"""
    params = []
    if status == "active":
        sql += " AND l.return_date IS NULL"
    elif status == "returned":
        sql += " AND l.return_date IS NOT NULL"
    elif status == "overdue":
        sql += " AND l.return_date IS NULL AND l.due_date<CURDATE()"
    sql += " ORDER BY l.loan_id DESC"
    return render_template("loans.html", loans=query(sql, tuple(params)), status=status)

@app.route("/loans/issue", methods=["GET", "POST"])
def issue_loan():
    book_rows = query("SELECT book_id,title,available_copies FROM books WHERE available_copies>0 ORDER BY title")
    member_rows = query("SELECT member_id,full_name,email FROM members WHERE status='Active' ORDER BY full_name")
    if request.method == "POST":
        conn = get_db()
        cur = conn.cursor()
        try:
            book_id = int(request.form["book_id"])
            member_id = int(request.form["member_id"])
            issue_date = request.form.get("issue_date") or str(date.today())
            due_date = request.form["due_date"]
            if due_date < issue_date:
                raise ValueError("Due date cannot be before issue date.")
            conn.start_transaction()
            cur.execute("SELECT available_copies FROM books WHERE book_id=%s FOR UPDATE", (book_id,))
            row = cur.fetchone()
            if not row or row[0] < 1:
                raise ValueError("No copies of this book are currently available.")
            cur.execute("SELECT status FROM members WHERE member_id=%s", (member_id,))
            m = cur.fetchone()
            if not m or m[0] != "Active":
                raise ValueError("Select an active member.")
            cur.execute("""INSERT INTO loans(book_id,member_id,issue_date,due_date,status)
                           VALUES(%s,%s,%s,%s,'Issued')""", (book_id, member_id, issue_date, due_date))
            cur.execute("UPDATE books SET available_copies=available_copies-1 WHERE book_id=%s", (book_id,))
            conn.commit()
            flash("Book issued successfully.", "success")
            return redirect(url_for("loans"))
        except (ValueError, Error) as e:
            conn.rollback()
            flash(f"Could not issue book: {e}", "error")
        finally:
            cur.close()
            conn.close()
    return render_template("issue_loan.html", books=book_rows, members=member_rows)

@app.post("/loans/<int:loan_id>/return")
def return_loan(loan_id):
    conn = get_db()
    cur = conn.cursor()
    try:
        conn.start_transaction()
        cur.execute("SELECT book_id,return_date FROM loans WHERE loan_id=%s FOR UPDATE", (loan_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError("Loan not found.")
        if row[1] is not None:
            raise ValueError("This book has already been returned.")
        cur.execute("UPDATE loans SET return_date=CURDATE(),status='Returned' WHERE loan_id=%s", (loan_id,))
        cur.execute("UPDATE books SET available_copies=LEAST(total_copies,available_copies+1) WHERE book_id=%s", (row[0],))
        conn.commit()
        flash("Book return recorded.", "success")
    except (ValueError, Error) as e:
        conn.rollback()
        flash(f"Return failed: {e}", "error")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("loans"))

@app.route("/reports")
def reports():
    categories = query("""SELECT c.category_name,COUNT(b.book_id) AS book_titles,
                          COALESCE(SUM(b.total_copies),0) AS copies
                          FROM categories c LEFT JOIN books b ON b.category_id=c.category_id
                          GROUP BY c.category_id ORDER BY c.category_name""")
    monthly = query("""SELECT DATE_FORMAT(issue_date,'%Y-%m') AS month,COUNT(*) AS issues
                        FROM loans GROUP BY DATE_FORMAT(issue_date,'%Y-%m')
                        ORDER BY month DESC LIMIT 6""")
    return render_template("reports.html", categories=categories, monthly=monthly)

@app.route("/export/books.csv")
def export_books():
    import csv
    from io import StringIO
    from flask import Response
    rows = query("""SELECT b.book_id,b.isbn,b.title,b.author,b.publisher,b.publication_year,
                     c.category_name,b.total_copies,b.available_copies,b.shelf_location
                     FROM books b LEFT JOIN categories c ON c.category_id=b.category_id ORDER BY b.title""")
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Book ID","ISBN","Title","Author","Publisher","Year","Category","Total Copies","Available Copies","Shelf"])
    for r in rows:
        writer.writerow([r.get(k) for k in ["book_id","isbn","title","author","publisher","publication_year","category_name","total_copies","available_copies","shelf_location"]])
    return Response("\ufeff" + output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition":"attachment; filename=library_books.csv"})

@app.route("/health")
def health():
    try:
        query("SELECT 1", one=True)
        return {"status":"ok","database":"connected"}
    except Error as e:
        return {"status":"error","message":str(e)}, 503

if __name__ == "__main__":
    try:
        init_db()
        print("Database connected. Open http://127.0.0.1:5000")
    except Error as e:
        print("Database connection failed:", e)
        print("Check MySQL is running and your .env settings are correct.")
    app.run(debug=True)
