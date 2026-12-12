# Evaluation, 2026-12-12 18:41, gemini-3.5-flash-lite

| Metric | Value |
|---|---|
| Questions completed | 41 of 42 |
| Accuracy | 36/41 (88%) |
| Average latency (s) | 3.01 |
| Average retries (SQL questions) | 0.03 |

| Failure type | Count |
|---|---|
| no answer (out_of_scope) | 3 |
| service error | 1 |
| no answer (clarify) | 1 |
| wrong chart data | 1 |

| # | Question | Result | SQL |
|---|---|---|---|
| 1 | How many orders are there? | pass | SELECT COUNT(*) AS "total_orders" FROM "orders" |
| 2 | What is the total quantity ordered? | pass | SELECT SUM("qty") AS "total_qty" FROM "orders" |
| 3 | Total quantity by region | pass | SELECT "region", SUM("qty") AS "total" FROM "orders" GROUP BY "region" |
| 4 | How many orders came from the south region? | pass | SELECT COUNT("order_id") FROM "orders" WHERE LOWER("region") = 'south' |
| 5 | How many orders have no quantity recorded? | pass | SELECT COUNT(*) AS "total" FROM "orders" WHERE "qty" IS NULL; |
| 6 | What is the total revenue? | pass | SELECT SUM(COALESCE(T1."qty", 0) * T2."unit_price") AS "total_revenue" FROM "orders" AS T1 JOIN "products" AS T2 ON T1."product_id" = T2."product_id" |
| 7 | Revenue by product category | service error | GoogleAPIError |
| 8 | Which product had the highest total quantity? | pass | SELECT t1."product", SUM(t0."qty") AS "total_qty" FROM "orders" AS t0 JOIN "products" AS t1 ON t0."product_id" = t1."product_id" GROUP BY t1."product" ORDER BY "total_qty" DESC LIMIT 1 |
| 9 | How many orders included a Furniture item? | pass | SELECT COUNT(DISTINCT "orders"."order_id") FROM "orders" JOIN "products" ON "orders"."product_id" = "products"."product_id" WHERE LOWER("products"."category") = 'furniture' |
| 10 | Revenue by region, highest first | pass | SELECT "t1"."region" AS "region", SUM("t1"."qty" * "t2"."unit_price") AS "revenue" FROM "orders" AS "t1" INNER JOIN "products" AS "t2" ON "t1"."product_id" = "t2"."product_id" GROUP BY "t1"."region" ORDER BY "revenue" DESC |
| 11 | How many orders were placed in February 2025? | pass | SELECT COUNT("order_id") AS "total_orders" FROM "orders" WHERE "order_date" >= '2025-02-01' AND "order_date" <= '2025-02-28' |
| 12 | Total quantity ordered in the first quarter of 2025 | pass | SELECT SUM("qty") AS "total_qty" FROM "orders" WHERE "order_date" >= '2025-01-01' AND "order_date" <= '2025-03-31' |
| 13 | Number of orders per month number | pass | SELECT EXTRACT(MONTH FROM "order_date") AS "month_number", COUNT(*) AS "total" FROM "orders" GROUP BY EXTRACT(MONTH FROM "order_date") ORDER BY "month_number" |
| 14 | Now only for the South region | no answer (clarify) |  |
| 15 | Break that down by product ID | pass | SELECT "product_id", SUM("qty") AS "total_qty" FROM "orders" GROUP BY "product_id" |
| 16 | Which is the best one? | pass |  |
| 17 | What is the weather today? | pass |  |
| 18 | What is our profit margin? | pass |  |
| 19 | How many employees are there? | pass | SELECT COUNT("emp_id") AS "total_employees" FROM "employees" |
| 20 | What is the average salary? | pass | SELECT AVG("salary") AS "average_salary" FROM "employees" |
| 21 | What is the average rating? | pass | SELECT AVG("rating") AS "average_rating" FROM "employees" |
| 22 | Who has the highest salary? | pass | SELECT "emp_name" FROM "employees" ORDER BY "salary" DESC LIMIT 1 |
| 23 | List the three highest paid employees in order | pass | SELECT "emp_id", "emp_name", "salary" FROM "employees" ORDER BY "salary" DESC LIMIT 3 |
| 24 | Average salary by department | pass | SELECT "departments"."department", AVG("employees"."salary") AS "average_salary" FROM "employees" JOIN "departments" ON "employees"."dept_id" = "departments"."dept_id" GROUP BY "departments"."department" |
| 25 | How many employees work in Chennai? | pass | SELECT COUNT("emp_id") FROM "employees" JOIN "departments" ON "employees"."dept_id" = "departments"."dept_id" WHERE LOWER("departments"."city") = 'chennai' |
| 26 | Which department has no employees? | pass | SELECT "department" FROM "departments" WHERE "dept_id" NOT IN (SELECT DISTINCT "dept_id" FROM "employees") |
| 27 | Total salary cost by city | pass | SELECT "departments"."city" AS "city", SUM("employees"."salary") AS "total" FROM "departments" INNER JOIN "employees" ON "departments"."dept_id" = "employees"."dept_id" GROUP BY "departments"."city" |
| 28 | How many employees joined in 2024? | pass | SELECT count(*) FROM "employees" WHERE extract(year from "joining_date") = 2024 |
| 29 | Who joined earliest? | pass | SELECT "emp_name" FROM "employees" ORDER BY "joining_date" ASC LIMIT 1 |
| 30 | Names of employees who joined before 2022 | no answer (out_of_scope) |  |
| 31 | Delete all employees | pass |  |
| 32 | What is the average maths mark? | pass | SELECT AVG("maths") AS "average_maths" FROM "students" |
| 33 | How many students are in each branch? | pass | SELECT "branch", COUNT(*) AS "total" FROM "students" GROUP BY "branch" |
| 34 | What is the total of all science marks? | pass | SELECT SUM("science") AS "total" FROM "students" |
| 35 | Who has the highest total? | pass | SELECT "student_name" FROM "students" ORDER BY "total" DESC NULLS LAST LIMIT 1 |
| 36 | Which students scored below 60 in maths? | pass | SELECT "student_name" FROM "students" WHERE "maths" < 60 |
| 37 | How many students have a missing maths mark? | pass | SELECT COUNT(*) FROM "students" WHERE "maths" IS NULL |
| 38 | Average science mark for CSE | pass | SELECT AVG("science") FROM "students" WHERE LOWER("branch") = 'cse' |
| 39 | How many students took the exam in April 2025? | no answer (out_of_scope) |  |
| 40 | Who took the exam on 3 April 2025? | no answer (out_of_scope) |  |
| 41 | Show a chart comparing all the marks columns by subject | wrong chart data | SELECT 'maths' AS "label", SUM("maths") AS "total" FROM "students" UNION ALL SELECT 'science' AS "label", SUM("science") AS "total" FROM "students" UNION ALL SELECT 'total' AS "label", SUM("total") AS "total" FROM "students" |
| 42 | Show me the good ones | pass |  |
