# AWS Serverless Expense Management & AI Analytics Platform

A full-stack, serverless personal finance web application deployed on AWS (`ap-south-1`, Asia Pacific – Mumbai) using **Terraform** and **GitHub Actions**. Users can securely sign in, record income and expenses, upload receipt images to S3 via pre-signed URLs, track monthly budgets, export CSV reports, and ask natural-language questions about their spending using **AI Financial Insights**.

**Live Demo:** https://d20mzsdiiacmi3.cloudfront.net

---

## How It Works
1. **Authentication:** Users sign up and log in through **Amazon Cognito**, receiving a JWT token used to authorize all API requests.
2. **Frontend Delivery:** The static HTML/CSS/JS web app is stored in a private **Amazon S3** bucket and served globally over HTTPS through **Amazon CloudFront**.
3. **API & Backend Logic:** Requests go through **Amazon API Gateway** (`expense-ai-dev-api`) to five Python 3.12 **AWS Lambda** functions handling expenses, budgets, receipts, CSV reports, and AI insights.
4. **Storage:** Transactions and monthly budgets are stored in **Amazon DynamoDB** using a single-table design (`PK`/`SK`), while uploaded receipts are stored in **Amazon S3** via pre-signed URLs.
5. **AI Financial Insights:** The `ai_insights` Lambda aggregates the user's monthly DynamoDB summary and generates insights via **Amazon Bedrock** (`apac.amazon.nova-micro-v1:0`) with a configurable **Gemini API** fallback controlled by the `AI_PROVIDER` environment variable.
6. **CI/CD Automation:** Every push to `main` triggers **GitHub Actions** to package the Lambdas, run Terraform infrastructure updates, sync the frontend to S3, and invalidate the CloudFront cache.

> **Note on Amazon Bedrock:** The `apac.amazon.nova-micro-v1:0` integration and least-privilege IAM policies are deployed via Terraform. Because the account currently has an applied Bedrock quota of `0` in `ap-south-1` pending AWS Support's next billing-cycle review, the live `ai_insights` Lambda is configured with `AI_PROVIDER=gemini` as a temporary fallback so AI Financial Insights and Ask AI work end-to-end.

---

## AWS Resources Used (`ap-south-1`)
- **Amazon CloudFront** — HTTPS CDN distribution (`EK5XQHR3SK7X6`) serving the web app.
- **Amazon S3** — Hosts the static frontend (`expense-ai-dev-frontend-3c8b01fc`) and stores uploaded receipt files.
- **Amazon Cognito** — User authentication and JWT authorization for API endpoints.
- **Amazon API Gateway** — REST API (`expense-ai-dev-api`, ID: `r0hbttwap2`) exposing `/expenses`, `/budgets`, `/receipts`, `/reports`, and `/ai-insights`.
- **AWS Lambda (5 functions)** — `expense-ai-dev-expenses`, `expense-ai-dev-budgets`, `expense-ai-dev-receipts`, `expense-ai-dev-reports`, and `expense-ai-dev-ai_insights` (Python 3.12).
- **Amazon DynamoDB** — NoSQL table (`expense-ai-dev-table`) storing user transactions and monthly budgets.
- **Amazon Bedrock** — Primary AI provider configured for `apac.amazon.nova-micro-v1:0`.
- **Amazon CloudWatch** — Logs and execution monitoring for all Lambda functions.
- **AWS IAM** — Least-privilege execution roles and policies for Lambda and deployment.

---

## Languages & Tools Used
- **Backend:** Python 3.12 (`boto3`, `urllib`)
- **Frontend:** HTML5, CSS3, JavaScript (ES6 Fetch API)
- **Infrastructure as Code (IaC):** Terraform (HCL)
- **CI/CD & Version Control:** Git, GitHub, GitHub Actions (YAML)
- **External AI Fallback:** Google Gemini API (`gemini-3.5-flash-lite`)

---

## Screenshots

### Web Application

#### 1. Live Dashboard
![Live Dashboard](screenshots/01-live-dashboard.png)
*Displays the live CloudFront web app with monthly summary cards (Monthly Income, Monthly Expenses, and Net Savings in ₹) and the **Add Transaction** form supporting optional receipt file uploads.*

#### 2. AI Financial Insights
![AI Financial Insights](screenshots/02-ai-insights.png)
*Shows the **AI Financial Insights** module answering a natural-language question ("where did i spend most") using the user's December 2026 DynamoDB summary (`food` at ₹6,000), alongside **Analyze Month** and **Download CSV Report**.*

#### 3. Transactions & Receipt Uploads
![Transactions and Receipts](screenshots/03-transactions-receipts.png)
*Lists saved December 2026 income and expense entries with search filtering, delete actions, and clickable **View** links for receipts uploaded to Amazon S3 via pre-signed URLs.*

---

### CI/CD & AWS Infrastructure (`ap-south-1`)

#### 4. GitHub Actions Deployment Pipeline
![GitHub Actions](screenshots/04-github-actions.png)
*Shows the **Deploy Serverless Expense AI** GitHub Actions workflow automating Lambda packaging, Terraform deployment, S3 frontend sync, and CloudFront cache invalidation on pushes to `main`.*

#### 5. AWS Lambda Functions
![Lambda Functions](screenshots/05-lambda-functions.png)
*Shows all five Python 3.12 Lambda functions powering the backend (`expenses`, `ai_insights`, `receipts`, `budgets`, and `reports`) deployed in `ap-south-1`.*

#### 6. Amazon API Gateway
![API Gateway](screenshots/06-api-gateway.png)
*Displays the active REST API (`expense-ai-dev-api`, ID `r0hbttwap2`) with configured resources (`/ai-insights`, `/budgets`, `/expenses`, `/receipts`, `/reports`) and CORS-enabled `OPTIONS`/`ANY` methods.*

#### 7. Amazon DynamoDB Table
![DynamoDB Table](screenshots/07-dynamodb-table.png)
*Shows stored single-table items inside `expense-ai-dev-table` using `PK` (`USER#...`) and `SK` (`BUDGET#...` / `TX#...`) keys with amount, category, and timestamp attributes.*

#### 8. Amazon CloudFront Distribution
![CloudFront Distribution](screenshots/08a-s3-cloudfront.png)
*Displays the enabled CloudFront distribution (`EK5XQHR3SK7X6`) serving `d20mzsdiiacmi3.cloudfront.net` from the S3 frontend origin.*

#### 9. Amazon S3 Frontend Bucket
![S3 Frontend Bucket](screenshots/08b-s3-cloudfront.png)
*Shows the S3 frontend bucket (`expense-ai-dev-frontend-3c8b01fc`) containing the deployed static assets (`index.html`, `css/`, and `js/`).*

#### 10. Amazon CloudWatch Logs
![CloudWatch Logs](screenshots/09-cloudwatch-logs.png)
*Shows Lambda execution logs under `/aws/lambda/expense-ai-dev-ai_insights`, including the `ThrottlingException` from Bedrock's `0` quota in `ap-south-1` that motivated adding the configurable Gemini fallback.*
