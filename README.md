
# 💰 FinSave – Savings & Interest Calculator

**FinSave** is a personal finance web application built with Python and Streamlit. It helps users calculate savings interest, compare savings options, set financial goals, and manage their savings plans.

**FinSave – Công cụ tính tiết kiệm và lãi suất** là ứng dụng tài chính cá nhân được xây dựng bằng Python và Streamlit. Ứng dụng hỗ trợ người dùng tính lãi suất tiết kiệm, so sánh các phương án gửi tiền, thiết lập mục tiêu tài chính và quản lý kế hoạch tiết kiệm.

---

## 📌 1. Project Overview – Tổng quan dự án

FinSave is designed to provide simple and accessible financial calculation tools.

The main objectives are:

- Help users understand simple and compound interest.
- Calculate regular monthly savings.
- Compare different savings options.
- Create and monitor financial goals.
- Store and review calculation history.
- Provide an administration dashboard.

**Mục tiêu của FinSave:**

- Hỗ trợ tính toán lãi đơn và lãi kép.
- Tính toán kế hoạch tiết kiệm định kỳ.
- So sánh các phương án tiết kiệm.
- Thiết lập và theo dõi mục tiêu tài chính.
- Lưu trữ và xem lại lịch sử tính toán.
- Cung cấp trang quản trị dành cho Admin.

---

## 🚀 2. Main Features – Các chức năng chính

### 2.1 Simple Interest Calculator – Tính lãi đơn

Calculate interest based on the original principal.

Tính tiền lãi dựa trên số vốn ban đầu.

Formula:

\[
A = P(1+rt)
\]

Where:

- A: Final amount – Tổng số tiền nhận được.
- P: Principal – Vốn ban đầu.
- r: Annual interest rate – Lãi suất năm.
- t: Time – Thời gian gửi.

### 2.2 Compound Interest Calculator – Tính lãi kép

Calculate interest when earned interest is added to the principal.

Tính lãi khi tiền lãi được cộng vào vốn để tiếp tục sinh lãi.

Formula:

\[
A=P\left(1+\frac{r}{n}\right)^{nt}
\]

Where:

- P: Initial principal.
- r: Annual interest rate.
- n: Compounding frequency per year.
- t: Number of years.

### 2.3 Regular Savings – Tiết kiệm định kỳ

Calculate the future value of regular monthly deposits.

Tính tổng giá trị tương lai khi người dùng gửi một khoản tiền cố định mỗi tháng.

### 2.4 Savings Comparison – So sánh tiết kiệm

Compare different savings options based on:

- Initial principal.
- Annual interest rate.
- Savings duration.
- Compounding frequency.

So sánh các phương án dựa trên số tiền gửi, lãi suất, kỳ hạn và tần suất ghép lãi.

### 2.5 Savings Goals – Mục tiêu tiết kiệm

Users can:

- Create financial goals.
- Set target amounts.
- Update current savings.
- Monitor progress.
- Calculate required monthly savings.

Người dùng có thể tạo mục tiêu tài chính, theo dõi tiến độ và tính số tiền cần tiết kiệm mỗi tháng.

### 2.6 Calculation History – Lịch sử tính toán

Users can:

- View saved calculations.
- Search and filter records.
- Review calculation details.
- Export history to Excel.
- Delete unwanted records.

### 2.7 Admin Dashboard – Trang quản trị

Administrators can:

- View system statistics.
- Manage user roles.
- Manage manually entered interest rates.
- Monitor calculation activities.
- View database statistics.

---

## 🛠️ 3. Technologies Used – Công nghệ sử dụng

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Web application framework |
| SQLite | Database management |
| Pandas | Data processing |
| Plotly | Interactive charts |
| Openpyxl | Excel export |
| GitHub | Source code management |
| Streamlit Cloud | Application deployment |

---

## 📁 4. Project Structure – Cấu trúc dự án

```text
FinSave/
│
├── app.py
├── database.py
├── calculations.py
├── auth.py
├── requirements.txt
├── .gitignore
├── README.md
│
├── pages/
│   ├── 1_Tinh_Lai_Don.py
│   ├── 2_Tinh_Lai_Kep.py
│   ├── 3_Tiet_Kiem_Dinh_Ky.py
│   ├── 4_So_Sanh_Tiet_Kiem.py
│   ├── 5_Muc_Tieu_Tiet_Kiem.py
│   ├── 6_Lich_Su.py
│   └── 7_Admin.py
│
└── assets/
    └── logo.png
```

**File descriptions – Chức năng từng file:**

| File | Description |
|---|---|
| `app.py` | Main application and dashboard |
| `database.py` | SQLite database operations |
| `calculations.py` | Financial calculation functions |
| `auth.py` | User authentication and authorization |
| `requirements.txt` | Required Python packages |
| `.gitignore` | Files excluded from Git |
| `README.md` | Project documentation |
| `pages/` | Application feature pages |
| `assets/` | Images and visual resources |

---

## 💻 5. Installation – Hướng dẫn cài đặt

### Step 1: Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

Replace `YOUR_GITHUB_REPOSITORY_URL` with your actual GitHub repository URL.

### Step 2: Open the project folder

```bash
cd FinSave
```

### Step 3: Create a virtual environment

```bash
python -m venv venv
```

Activate the environment:

**Windows:**

```bash
venv\Scripts\activate
```

**macOS / Linux:**

```bash
source venv/bin/activate
```

### Step 4: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Run the application

```bash
streamlit run app.py
```

The application will open in your browser.

---

## 🔐 6. Admin Configuration – Cấu hình Admin

FinSave uses a role-based authentication system.

There are two main roles:

| Role | Permissions |
|---|---|
| User | Use financial calculators and manage personal data |
| Admin | Access the administration dashboard |

The initial administrator should be configured using Streamlit Secrets.

Example configuration:

```toml
[admin]
username = "admin"
password = "YOUR_STRONG_ADMIN_PASSWORD"
```

For local development, save this configuration in:

```text
.streamlit/secrets.toml
```

For Streamlit Cloud, enter the same configuration in the application's Secrets settings.

**Important:** Never upload `secrets.toml` or real passwords to a public GitHub repository.

---

## 🗄️ 7. Database – Cơ sở dữ liệu

FinSave uses SQLite to store application data.

The database contains the following tables:

| Table | Description |
|---|---|
| `users` | User accounts and roles |
| `calculations` | Calculation history |
| `savings_goals` | Personal savings goals |
| `interest_rates` | Manually entered interest rates |
| `settings` | Application settings |

The SQLite database file is created automatically when the application initializes.

For production deployment, use a persistent database service. A local SQLite file on Streamlit Cloud may not reliably retain data across restarts or redeployments.

---

## ☁️ 8. Deployment – Triển khai ứng dụng

FinSave can be deployed using Streamlit Community Cloud.

### Step 1

Push your project to GitHub.

### Step 2

Visit:

https://share.streamlit.io/

### Step 3

Sign in with your GitHub account.

### Step 4

Select your FinSave repository.

### Step 5

Choose:

```text
app.py
```

as the main application file.

### Step 6

Configure your Admin credentials in Streamlit Cloud Secrets.

### Step 7

Click Deploy.

Streamlit Cloud will install the dependencies and launch the application.

---

## 🔒 9. Security Considerations – Lưu ý bảo mật

- Passwords should be stored as password hashes, not plain text.
- Admin credentials should be configured through Secrets.
- Users should only access their own financial records.
- Admin pages should require administrator authorization.
- Database backups should be maintained.
- Sensitive files should never be committed to public repositories.

---

## ⚠️ 10. Disclaimer – Tuyên bố miễn trừ trách nhiệm

FinSave is an educational and financial calculation tool.

The results are estimates based on the information entered by users. Actual interest payments may differ depending on bank policies, deposit conditions, fees, taxes, and other factors.

FinSave does not provide banking services, investment products, or guaranteed financial returns.

FinSave là công cụ hỗ trợ tính toán và tham khảo. Kết quả không đảm bảo phản ánh chính xác số tiền thực tế người dùng nhận được từ ngân hàng.

---

## 👨‍💻 11. Project Information – Thông tin dự án

**Project Name:** FinSave

**Category:** Personal Finance / Financial Technology

**Programming Language:** Python

**Framework:** Streamlit

**Database:** SQLite

**Development Status:** Prototype / Under Development

---

## 📌 12. Future Improvements – Định hướng phát triển

Planned improvements include:

- Integration with persistent cloud databases.
- More advanced financial calculators.
- Automatic interest-rate data updates from reliable sources.
- Enhanced user profile management.
- Improved financial analytics.
- Mobile-friendly interface.
- Data backup and recovery tools.

---

**FinSave – Making Savings Planning Easier.**

*Quản lý tiết kiệm thông minh, lập kế hoạch tài chính hiệu quả.*
