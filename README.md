# DATAHUB – Library Management System (DBMS Mini Project)

A full-stack Library Management System built with **Python Flask + MySQL + HTML/CSS/JavaScript**. It demonstrates relational database design, CRUD operations, search and retrieval, joins, indexes, constraints, transactions, and reporting.

## Features

- Dashboard with book, copy, member, active-loan and overdue statistics
- Book catalogue: create, read, update, delete, search and category filtering
- Member registry: create, read, update, delete and search
- Issue books and record returns
- Transaction-safe issue/return operations to prevent incorrect copy counts
- Overdue status calculation
- Reports by category and monthly borrowing
- Export the book catalogue to CSV
- Relational schema with primary keys, foreign keys, unique constraints and indexes

## Requirements

- Python 3.10+
- MySQL Server 8.0+
- MySQL Workbench (recommended, optional)
- VS Code (optional)

## Setup (Windows)

### 1. Extract the ZIP
Extract `DATAHUB_Library_DBMS.zip` into a folder, for example `C:\Projects\DATAHUB_Library_DBMS`.

### 2. Create the database
Start MySQL Server. Open MySQL Workbench, connect to your local server, open `schema.sql`, and execute the script. It creates `library_db`, all tables and sample records.

Alternatively, from Command Prompt:
```bash
mysql -u root -p < schema.sql
```

### 3. Configure database credentials
Copy `.env.example` and rename the copy to `.env`. Update `DB_USER` and `DB_PASSWORD` to match your MySQL installation.

Example:
```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_actual_password
DB_NAME=library_db
```

### 4. Install Python packages
Open a terminal in the project folder:
```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

### 5. Run the website
```bash
python app.py
```
Open this address in your browser:
`http://127.0.0.1:5000`

The app creates missing tables at startup, but run `schema.sql` first to create the database and insert sample data.

## Project structure

```text
DATAHUB_Library_DBMS/
├── app.py
├── schema.sql
├── requirements.txt
├── .env.example
├── README.md
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── books.html
│   ├── book_form.html
│   ├── members.html
│   ├── member_form.html
│   ├── loans.html
│   ├── issue_loan.html
│   └── reports.html
└── static/
    ├── style.css
    └── app.js
```

## Database design

- `categories(category_id PK)` → one category can contain many books
- `books(book_id PK, category_id FK)` → stores catalogue and copy availability
- `members(member_id PK)` → stores library member details
- `loans(loan_id PK, book_id FK, member_id FK)` → connects a member to a borrowed book

Relationship summary:
- Category **1 : N** Books
- Book **1 : N** Loans
- Member **1 : N** Loans

## DBMS concepts to explain in your viva

| Concept | Where it is used |
|---|---|
| Primary key | IDs in all four tables |
| Foreign key | `books.category_id`, `loans.book_id`, `loans.member_id` |
| UNIQUE | ISBN, category name, member email |
| NOT NULL | Required title, author, member name |
| CHECK | Available copies cannot exceed total copies |
| Indexing | Book title/author and loan lookup columns |
| Joins | Dashboard, loans and reports combine related tables |
| Aggregate functions | COUNT, SUM, GROUP BY |
| Transactions | Issue/return updates loan and book copy count together |
| CRUD | Book and member management |

## Notes

- This is an academic demonstration project, not a production-ready public library service.
- The starter app does not include user login/role management. Add authentication before deploying publicly.
- Use a strong `SECRET_KEY` and keep `.env` private.
- If MySQL reports an access denied error, verify the username/password in `.env`.
