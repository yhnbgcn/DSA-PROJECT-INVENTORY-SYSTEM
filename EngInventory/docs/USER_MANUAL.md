# stox. — User Manual

**School of Engineering Equipment & Tools Dispensing System**

---

## 1. About stox.

**stox.** This system permits School of Engineering students and faculty to borrow equipment and tools while enabling administrators to manage and see the inventory. It is designed to run completely offline on a Windows PC.

| Role | What You Can Do |
| --- | :--- |
| **Admin** | **Everything**; see all borrowed tools, add and delete items, reject waitlist requests, export reports, and back up and restore data. |
| **Student/Faculty** | Search and browse, borrow, join a waitlist, return and undo own loans, and edit own profile. |

---

## 2. Installing

* **System Requirements:** Windows 10 or 11 (64-bit).
* Double-click `EngInventory_Setup_1.0.0.exe`.
* If Windows shows **"Windows protected your PC"**, click **More info**, then **Run anyway**. This happens because the installer is not code-signed.
* Accept the defaults (installs to `C:\Program Files\stox`). Check **Create a desktop icon** if you want one, keep **Launch stox.** checked, and click **Finish**.
* Sign in with a demo account (see **Section 3**). The first launch creates the database and sample items.

---

## 3. Signing In

* Type your username and password and press **Enter**.
* **No account?** Click **Create Account**, fill in your full name, ID number, role, username, and a password of at least 6 characters.
* To close the app from this screen, click **Exit** and confirm.

| Demo Account | Password | Role |
| :--- | :--- | :--- |
| `admin` | `admin1234` | Admin |
| `student` | `student1234` | Student |
| `faculty` | `faculty1234` | Faculty |

---

## 4. Finding Your Way Around

The sidebar on the left has five pages: **Home**, **Browse**, **Waitlist**, **Borrow**, and **Return**. The icon at the bottom left signs you out. At the top right is the notification bell for overdue items, followed by your name, which opens your profile when clicked.

---

## 5. Searching the Inventory

1. Click **Browse**.
2. Type in the search box: results update as you type, and suggestions appear below it.
3. To immediately find a specific item, type its item ID or serial number in **Type Code**.
4. Narrow the list with the **Product type** and **Status** drop-downs, or sort with **A-Z/Product type** or a column header.

---

## 6. Adding an Item with a Photo (Admin)

1. On **Home**, click **Upload Item**, or on **Browse**, click **+Add Item**.
2. Fill in every field marked with a star (`*`): **Name**, **Category**, **Manufacturer**, **Model**, **Serial No.**, **Quantity**, **Condition**, **Storage Location**, and **Date Acquired**. The **Item ID** is created automatically.
3. Click **Choose Photo** and select a **JPG** or **PNG** of **2 MB or less**.
4. Click **Save item**.

> **Note:** Duplicate serial numbers and entries with the same name and model are rejected with a message.

---

## 7. Borrowing Equipment

1. Click **Borrow**, then **+Borrow item** (or double-click an item in **Browse** and click **Borrow**).
2. Type the item code. The panel on the right shows the photo and how many units are available.
3. Check your ID number and name (students and faculty are filled in automatically) and type the purpose.
4. Type the due date as `mm/dd/yyyy` (for example, `12/05/2026`). Past dates are rejected.
5. Click **Borrow**.

* **If no units are available:** The button reads **Join waitlist**, and you are queued first-come, first-served. When someone returns the item, the first person in the queue receives it automatically for **7 days**.
* **Overdue items:** Overdue loans appear at the top of the **Borrow** page with a red **Overdue** label, and the notification bell shows how many there are.

---

## 8. Returning Equipment

1. Click **RETURN**, then enter the **Return Item** details.
2. Choose the loan and the item's condition: **Good**, **Damaged**, or **Lost**.
3. Click **Return**.

* **Condition handling:** **Good** and **Damaged** items go back into stock. A **Lost** item reduces the total quantity. If people are waiting, the next person in line is promoted automatically.
* **Undo:** If you made a mistake, click **Undo last return** or press `Ctrl+Z`, then confirm. This reverses the most recent return and any promotion it caused.

---

## 9. The Waitlist Page

This page displays all requests along with their status (**Pending**, **Approved**, or **Rejected**) and queue priority:
* **High:** First in line
* **Medium:** Second and third in line
* **Low:** All subsequent entries

Administrators can remove a pending request from the queue by selecting it and clicking **Reject selected**.

---

## 10. Your Profile

Click your name at the top right to open your profile. From there, you can:
* Upload or delete your photo
* Edit your details and click **Save profile**
* Change your password
* Switch between light and dark mode
* Sign out

Admins also see **Admin tools**.

---

## 11. Reports, Backup and Restore (Admin)

* **Reports:** From the **Home** screen, select **Export CSV** or **Export PDF** to download the borrowing history. For date filtering, sorting, and current inventory reports, open your profile, go to **Admin tools**, and select **Reports**.
* **Backup:** Go to **Admin tools > Backup / Restore** and click **Create backup** to save a ZIP file containing your database and item images.
* **Restore:** Click **Restore from backup**, select a backup file, and confirm. This permanently replaces all current system data.

---

## 12. Keyboard Shortcuts

| Keys | Action |
| :--- | :--- |
| `Ctrl+F` | Jump to the search box |
| `Ctrl+Z` | Undo the last return |
| `Enter` | Sign in or confirm a form |

---

## 13. Where Your Data Is Stored

Data is stored automatically in `%LOCALAPPDATA%\EngInventory` (including `inventory.db`, photos, backups, and `logs\app.log`). Perform regular backups to prevent data loss.

---

## 14. Troubleshooting

| Problem | What to Do |
| :--- | :--- |
| **Wrong Username or Password** | Check Caps Lock. If the admin password is lost, ask the developer to run the reset command. |
| **"stox. is already running"** | Only one copy can run at a time. Close the other window, or end it in Task Manager. |
| **A photo is rejected** | Use a JPG or PNG of **2 MB or less**. |
| **"Due date cannot be in the past"** | Type today's date or later as `mm/dd/yyyy`. |
| **Windows blocks the installer** | Click **More info**, then **Run anyway**. |

---

## 15. Uninstalling

Go to **Windows Settings > Apps**, find **stox.**, and click **Uninstall**. Note that your application data stays saved in `%LOCALAPPDATA%\EngInventory`—remove that folder if you wish to erase all files.
