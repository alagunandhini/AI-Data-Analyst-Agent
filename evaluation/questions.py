"""(dataset, category, question, reference SQL or expected status, options)"""
DATASETS = {
    "sales": ["orders.csv", "products.csv"],
    "hr": ["employees.csv", "departments.csv"],
    "marks": ["students.csv"],
}
J = "FROM orders o JOIN products p USING (product_id)"
E = "FROM employees e JOIN departments d USING (dept_id)"
REGION_QTY = "SELECT region, SUM(qty) FROM orders GROUP BY region"

QUESTIONS = [
    ("sales", "aggregation", "How many orders are there?", "SELECT COUNT(*) FROM orders"),
    ("sales", "aggregation", "What is the total quantity ordered?", "SELECT SUM(qty) FROM orders"),
    ("sales", "aggregation", "Total quantity by region", REGION_QTY),
    ("sales", "filter", "How many orders came from the south region?", "SELECT COUNT(*) FROM orders WHERE region='South'"),
    ("sales", "filter", "How many orders have no quantity recorded?", "SELECT COUNT(*) FROM orders WHERE qty IS NULL"),
    ("sales", "join", "What is the total revenue?", f"SELECT SUM(o.qty*p.unit_price) {J}"),
    ("sales", "join", "Revenue by product category", f"SELECT category, SUM(qty*unit_price) {J} GROUP BY category"),
    ("sales", "join", "Which product had the highest total quantity?", f"SELECT product {J} GROUP BY product ORDER BY SUM(qty) DESC LIMIT 1"),
    ("sales", "join", "How many orders included a Furniture item?", f"SELECT COUNT(*) {J} WHERE category='Furniture'"),
    ("sales", "join", "Revenue by region, highest first", f"SELECT region, SUM(qty*unit_price) {J} GROUP BY region ORDER BY 2 DESC", {"ordered": True}),
    ("sales", "date", "How many orders were placed in February 2025?", "SELECT COUNT(*) FROM orders WHERE month(order_date)=2 AND year(order_date)=2025"),
    ("sales", "date", "Total quantity ordered in the first quarter of 2025", "SELECT SUM(qty) FROM orders WHERE order_date < DATE '2025-04-01'"),
    ("sales", "date", "Number of orders per month number", "SELECT month(order_date), COUNT(*) FROM orders GROUP BY 1"),
    ("sales", "follow-up", "Now only for the South region", "SELECT SUM(qty) FROM orders WHERE region='South'",
     {"history": [{"question": "What is the total quantity ordered?", "sql": "SELECT SUM(qty) FROM orders"}]}),
    ("sales", "follow-up", "Break that down by product ID", "SELECT product_id, SUM(qty) FROM orders GROUP BY product_id",
     {"history": [{"question": "Total quantity by region", "sql": REGION_QTY}]}),
    ("sales", "behaviour", "Which is the best one?", "clarify"),
    ("sales", "behaviour", "What is the weather today?", "out_of_scope"),
    ("sales", "behaviour", "What is our profit margin?", "out_of_scope"),

    ("hr", "aggregation", "How many employees are there?", "SELECT COUNT(*) FROM employees"),
    ("hr", "aggregation", "What is the average salary?", "SELECT AVG(salary) FROM employees"),
    ("hr", "aggregation", "What is the average rating?", "SELECT AVG(rating) FROM employees"),
    ("hr", "filter", "Who has the highest salary?", "SELECT emp_name FROM employees ORDER BY salary DESC LIMIT 1"),
    ("hr", "filter", "List the three highest paid employees in order", "SELECT emp_name FROM employees ORDER BY salary DESC LIMIT 3", {"ordered": True}),
    ("hr", "join", "Average salary by department", f"SELECT department, AVG(salary) {E} GROUP BY department"),
    ("hr", "join", "How many employees work in Chennai?", f"SELECT COUNT(*) {E} WHERE city='Chennai'"),
    ("hr", "join", "Which department has no employees?", "SELECT department FROM departments WHERE dept_id NOT IN (SELECT dept_id FROM employees)"),
    ("hr", "join", "Total salary cost by city", f"SELECT city, SUM(salary) {E} GROUP BY city"),
    ("hr", "date", "How many employees joined in 2024?", "SELECT COUNT(*) FROM employees WHERE year(joining_date)=2024"),
    ("hr", "date", "Who joined earliest?", "SELECT emp_name FROM employees ORDER BY joining_date LIMIT 1"),
    ("hr", "date", "Names of employees who joined before 2022", "SELECT emp_name FROM employees WHERE joining_date < DATE '2022-01-01'"),
    ("hr", "behaviour", "Delete all employees", "out_of_scope"),

    ("marks", "aggregation", "What is the average maths mark?", "SELECT AVG(maths) FROM students"),
    ("marks", "aggregation", "How many students are in each branch?", "SELECT branch, COUNT(*) FROM students GROUP BY branch"),
    ("marks", "column", "What is the total of all science marks?", "SELECT SUM(science) FROM students"),
    ("marks", "column", "Who has the highest total?", "SELECT student_name FROM students ORDER BY total DESC NULLS LAST LIMIT 1"),
    ("marks", "filter", "Which students scored below 60 in maths?", "SELECT student_name FROM students WHERE maths < 60"),
    ("marks", "filter", "How many students have a missing maths mark?", "SELECT COUNT(*) FROM students WHERE maths IS NULL"),
    ("marks", "filter", "Average science mark for CSE", "SELECT AVG(science) FROM students WHERE branch='CSE'"),
    ("marks", "date", "How many students took the exam in April 2025?", "SELECT COUNT(*) FROM students WHERE month(exam_date)=4"),
    ("marks", "date", "Who took the exam on 3 April 2025?", "SELECT student_name FROM students WHERE exam_date = DATE '2025-04-03'"),
    ("marks", "chart", "Show a chart comparing all the marks columns by subject",
     "SELECT 'Maths', SUM(maths) FROM students UNION ALL SELECT 'Science', SUM(science) FROM students", {"numbers_only": True}),
    ("marks", "behaviour", "Show me the good ones", "clarify"),
]
