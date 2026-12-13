# Digital Diary – Personal Journal Management System

A web-based Digital Diary application developed using **Python, Flask, and SQLite**, designed to provide users with a secure and organized platform for creating, managing, and maintaining personal diary entries.

The application integrates a basic keyword-based sentiment analysis mechanism to identify the emotional tone of written entries, providing users with additional insight into their journal content.

## Key Features

- **User Authentication:** Registration, login, and logout functionality.
- **Personal Diary Management:** Create, view, edit, and delete diary entries.
- **Database Management:** Store and manage user information and diary entries using SQLite.
- **Sentiment Analysis:** Analyze diary content and classify entries into four categories:
  - Positive
  - Challenging
  - Balanced
  - Neutral
- **Mood & Category Management:** Organize entries using mood and category information.
- **Favorites:** Mark important diary entries as favorites.
- **Image Uploads:** Attach images to diary entries.
- **Dashboard Statistics:** View summarized information about diary activity.
- **PDF Export:** Download diary entries in PDF format.
- **User-Specific Records:** Maintain separate diary records for individual users.

## Technology Stack

| Technology | Application |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| Flask-SQLAlchemy | Database ORM |
| SQLite | Database management |
| HTML/CSS | Web interface |

## Sentiment Analysis

The application implements a keyword-based sentiment analysis approach using predefined positive and negative word dictionaries.

The `analyze_entry_sentiment(text)` function examines the written diary entry and identifies its sentiment category.

The four possible classifications are:

- **Positive:** Content containing predominantly positive expressions.
- **Challenging:** Content containing predominantly negative expressions.
- **Balanced:** Content containing a mixture of positive and negative expressions.
- **Neutral:** Content without significant positive or negative indicators.

This feature provides a simple way to understand the emotional tone of diary entries.

## Database Architecture

The application uses SQLite with Flask-SQLAlchemy for database operations.

The database contains two primary models:

- **User:** Stores user-related information.
- **Entry:** Stores individual diary entries and their associated information.

A one-to-many relationship connects users with their diary entries, allowing each user to maintain multiple personal records.

## Installation & Setup

### 1. Clone the Repository

```bash
git clone YOUR_REPOSITORY_URL
```

### 2. Navigate to the Project Directory

```bash
cd Digital-Diary
```

### 3. Install Dependencies

```bash
pip install flask flask-sqlalchemy
```

### 4. Run the Application

```bash
python app.py
```

Open the local development URL displayed in your terminal to access the application.

## Project Structure

The main application logic and database models are maintained in `app.py`. The application uses SQLite for persistent data storage.

## Project Objectives

- Develop a practical web-based personal diary system.
- Implement CRUD operations using Python and SQLite.
- Understand database relationships and ORM concepts.
- Implement user authentication and session management.
- Explore basic text processing and sentiment classification.

## Future Enhancements

- Advanced sentiment analysis using NLP techniques.
- Improved data visualization and mood tracking.
- Enhanced search and filtering capabilities.
- Additional security and privacy improvements.

## Author

**Sarbik Dhara**

Computer Science & Engineering

A project demonstrating practical implementation of Python web development, database management, and basic sentiment analysis.

---

*Developed as an academic project.*
