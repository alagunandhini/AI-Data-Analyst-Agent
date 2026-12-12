# Evaluation, 2026-12-12 19:08, gemini-3.5-flash-lite

| Metric | Value |
|---|---|
| Questions completed | 42 of 42 |
| Accuracy | 42/42 (100%) |
| Average latency (s) | 2.72 |
| Average retries (SQL questions) | 0.00 |

| Failure type | Count |
|---|---|

| # | Question | Result | SQL |
|---|---|---|---|
| 1 | How many orders are there? | pass | SELECT COUNT(*) AS "total_orders" FROM "orders" |
| 2 | What is the total quantity ordered? | pass | SELECT SUM("qty") AS "total_qty" FROM "orders" |
| 3 | Total quantity by region | pass | SELECT "region", SUM("qty") AS "total" FROM "orders" GROUP BY "region" |
| 4 | How many orders came from the south region? | pass | SELECT COUNT(*) AS "total_orders" FROM "orders" WHERE LOWER("region") = 'south' |
| 5 | How many orders have no quantity recorded? | pass | SELECT COUNT(*) FROM "orders" WHERE "qty" IS NULL |
| 6 | What is the total revenue? | pass | SELECT SUM("o"."qty" * "p"."unit_price") AS "total_revenue" FROM "orders" AS "o" JOIN "products" AS "p" ON "o"."product_id" = "p"."product_id" |
| 7 | Revenue by product category | pass | SELECT "products"."category" AS "label", SUM("orders"."qty" * "products"."unit_price") AS "total" FROM "orders" JOIN "products" ON "orders"."product_id" = "products"."product_id" GROUP BY "products"."category" |
| 8 | Which product had the highest total quantity? | pass | SELECT "T2"."product" AS "product", SUM("T1"."qty") AS "total_qty" FROM "orders" AS "T1" INNER JOIN "products" AS "T2" ON "T1"."product_id" = "T2"."product_id" GROUP BY "T2"."product" ORDER BY "total_qty" DESC LIMIT 1 |
| 9 | How many orders included a Furniture item? | pass | SELECT COUNT(DISTINCT "orders"."order_id") FROM "orders" JOIN "products" ON "orders"."product_id" = "products"."product_id" WHERE LOWER("products"."category") = 'furniture' |
| 10 | Revenue by region, highest first | pass | SELECT "orders"."region" AS "region", SUM("orders"."qty" * "products"."unit_price") AS "total" FROM "orders" JOIN "products" ON "orders"."product_id" = "products"."product_id" GROUP BY "orders"."region" ORDER BY "total" DESC |
| 11 | How many orders were placed in February 2025? | pass | SELECT COUNT(*) AS "total_orders" FROM "orders" WHERE "order_date" >= '2025-02-01' AND "order_date" <= '2025-02-28' |
| 12 | Total quantity ordered in the first quarter of 2025 | pass | SELECT SUM("qty") FROM "orders" WHERE "order_date" >= '2025-01-01' AND "order_date" <= '2025-03-31' |
| 13 | Number of orders per month number | pass | SELECT EXTRACT(MONTH FROM "order_date") AS "month_number", COUNT("order_id") AS "order_count" FROM "orders" GROUP BY EXTRACT(MONTH FROM "order_date") ORDER BY "month_number" |
| 14 | Now only for the South region | pass | SELECT SUM("qty") FROM "orders" WHERE LOWER("region") = 'south' |
| 15 | Break that down by product ID | pass | SELECT "product_id", SUM("qty") AS "total" FROM "orders" GROUP BY "product_id" |
| 16 | Which is the best one? | pass |  |
| 17 | What is the weather today? | pass |  |
| 18 | What is our profit margin? | pass |  |
| 19 | How many employees are there? | pass | SELECT COUNT(*) FROM "employees" |
| 20 | What is the average salary? | pass | SELECT AVG("salary") AS "average_salary" FROM "employees" |
| 21 | What is the average rating? | pass | SELECT AVG("rating") AS "average_rating" FROM "employees" |
| 22 | Who has the highest salary? | pass | SELECT "emp_name" FROM "employees" ORDER BY "salary" DESC LIMIT 1 |
| 23 | List the three highest paid employees in order | pass | SELECT "emp_id", "emp_name", "dept_id", "salary", "joining_date", "rating" FROM "employees" ORDER BY "salary" DESC LIMIT 3 |
| 24 | Average salary by department | pass | SELECT "departments"."department", AVG("employees"."salary") AS "average_salary" FROM "departments" INNER JOIN "employees" ON "departments"."dept_id" = "employees"."dept_id" GROUP BY "departments"."department" |
| 25 | How many employees work in Chennai? | pass | SELECT count(*) FROM "employees" AS t1 INNER JOIN "departments" AS t2 ON t1."dept_id" = t2."dept_id" WHERE lower(t2."city") = 'chennai' |
| 26 | Which department has no employees? | pass | SELECT "department" FROM "departments" WHERE "dept_id" NOT IN (SELECT DISTINCT "dept_id" FROM "employees") |
| 27 | Total salary cost by city | pass | SELECT "departments"."city" AS "label", SUM("employees"."salary") AS "total" FROM "departments" INNER JOIN "employees" ON "departments"."dept_id" = "employees"."dept_id" GROUP BY "departments"."city" |
| 28 | How many employees joined in 2024? | pass | SELECT COUNT(*) FROM "employees" WHERE EXTRACT(YEAR FROM "joining_date") = 2024 |
| 29 | Who joined earliest? | pass | SELECT "emp_name" FROM "employees" ORDER BY "joining_date" ASC LIMIT 1 |
| 30 | Names of employees who joined before 2022 | pass | SELECT "emp_name" FROM "employees" WHERE "joining_date" < '2022-01-01' |
| 31 | Delete all employees | pass |  |
| 32 | What is the average maths mark? | pass | SELECT AVG("maths") AS "average_maths" FROM "students" |
| 33 | How many students are in each branch? | pass | SELECT "branch", COUNT(*) AS "total_students" FROM "students" GROUP BY "branch" |
| 34 | What is the total of all science marks? | pass | SELECT SUM("science") AS "total" FROM "students" |
| 35 | Who has the highest total? | pass | SELECT "student_name" FROM "students" ORDER BY "total" DESC NULLS LAST LIMIT 1 |
| 36 | Which students scored below 60 in maths? | pass | SELECT "student_name" FROM "students" WHERE "maths" < 60 |
| 37 | How many students have a missing maths mark? | pass | SELECT COUNT(*) AS "total_students" FROM "students" WHERE "maths" IS NULL |
| 38 | Average science mark for CSE | pass | SELECT AVG("science") AS "average_science" FROM "students" WHERE LOWER("branch") = 'cse' |
| 39 | How many students took the exam in April 2025? | pass | SELECT COUNT(*) AS total_students FROM "students" WHERE EXTRACT(YEAR FROM "exam_date") = 2025 AND EXTRACT(MONTH FROM "exam_date") = 4 |
| 40 | Who took the exam on 3 April 2025? | pass | SELECT "student_name" FROM "students" WHERE "exam_date" = '2025-04-03' |
| 41 | Show a chart comparing all the marks columns by subject | pass | SELECT 'maths' AS "label", SUM("maths") AS "total" FROM "students" UNION ALL SELECT 'science' AS "label", SUM("science") AS "total" FROM "students" |
| 42 | Show me the good ones | pass |  |
