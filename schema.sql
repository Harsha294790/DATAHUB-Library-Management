CREATE DATABASE IF NOT EXISTS library_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE library_db;

CREATE TABLE IF NOT EXISTS categories (
  category_id INT AUTO_INCREMENT PRIMARY KEY,
  category_name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS books (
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
  CONSTRAINT fk_book_category FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE SET NULL,
  CONSTRAINT chk_book_copies CHECK (total_copies >= 0 AND available_copies >= 0 AND available_copies <= total_copies),
  INDEX idx_book_title (title),
  INDEX idx_book_author (author)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS members (
  member_id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(140) NOT NULL,
  email VARCHAR(160) NOT NULL UNIQUE,
  phone VARCHAR(20),
  address VARCHAR(255),
  joined_on DATE NOT NULL DEFAULT (CURRENT_DATE),
  status ENUM('Active','Inactive') NOT NULL DEFAULT 'Active'
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS loans (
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
) ENGINE=InnoDB;

INSERT IGNORE INTO categories(category_name) VALUES
('Computer Science'),('Fiction'),('Science'),('Mathematics'),('History'),('Business');

INSERT IGNORE INTO books(isbn,title,author,publisher,publication_year,category_id,total_copies,available_copies,shelf_location)
VALUES
('9780132350884','Clean Code','Robert C. Martin','Prentice Hall',2008,1,5,5,'A-01'),
('9780134685991','Effective Java','Joshua Bloch','Addison-Wesley',2018,1,3,3,'A-02'),
('9780743273565','The Great Gatsby','F. Scott Fitzgerald','Scribner',1925,2,4,4,'B-01'),
('9780140449136','The Odyssey','Homer','Penguin Classics',1996,2,2,2,'B-02'),
('9780262033848','Introduction to Algorithms','Thomas H. Cormen','MIT Press',2009,1,4,4,'A-03'),
('9780553380163','A Brief History of Time','Stephen Hawking','Bantam',1988,3,2,2,'C-01');

INSERT IGNORE INTO members(full_name,email,phone,address,status) VALUES
('Aarav Sharma','aarav@example.com','9876543210','Tumakuru','Active'),
('Diya Rao','diya@example.com','9876501234','Bengaluru','Active'),
('Kabir Patel','kabir@example.com','9123456780','Mysuru','Active');
