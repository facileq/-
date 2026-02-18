# Social Network Database Schema

Complete database schema for a mini social network with user profiles, posts, likes, comments, follows, private messaging, and notifications.

## Features

- ✅ User profiles with authentication
- ✅ Posts with text, images, and videos
- ✅ Like system
- ✅ Comment system (with nested replies)
- ✅ Follow/unfollow functionality
- ✅ Private messaging (one-on-one conversations)
- ✅ Notification system
- ✅ Cascading deletes
- ✅ Automatic notification triggers
- ✅ Optimized indexes for common queries

## Database Schema Overview

### Core Tables

1. **users** - User accounts and profiles
2. **posts** - User-generated posts
3. **likes** - Many-to-many relationship between users and posts
4. **comments** - Comments on posts (supports nested replies)
5. **follows** - Many-to-many relationship for user following
6. **conversations** - Private message conversations between two users
7. **messages** - Individual messages within conversations
8. **notifications** - User notifications for various events

## Quick Start

### 1. Create Database

```bash
# Connect to PostgreSQL
psql -U postgres

# Create database
CREATE DATABASE social_network;

# Connect to the database
\c social_network
```

### 2. Run Schema

```bash
psql -U postgres -d social_network -f schema.sql
```

### 3. Verify Tables

```sql
\dt  -- List all tables
\d users  -- Describe users table
```

## Common Queries

### Get User Timeline (Posts from Followed Users)

```sql
SELECT 
    p.id,
    p.content,
    p.created_at,
    u.username,
    u.avatar_url,
    COUNT(DISTINCT l.id) as like_count,
    COUNT(DISTINCT c.id) as comment_count
FROM posts p
JOIN users u ON p.user_id = u.id
JOIN follows f ON f.following_id = p.user_id
LEFT JOIN likes l ON p.id = l.post_id
LEFT JOIN comments c ON p.id = c.post_id AND c.is_deleted = FALSE
WHERE f.follower_id = 'user-uuid-here'
  AND p.is_deleted = FALSE
GROUP BY p.id, u.username, u.avatar_url
ORDER BY p.created_at DESC
LIMIT 20;
```

### Get User's Posts

```sql
SELECT p.*, 
       COUNT(DISTINCT l.id) as like_count,
       COUNT(DISTINCT c.id) as comment_count
FROM posts p
LEFT JOIN likes l ON p.id = l.post_id
LEFT JOIN comments c ON p.id = c.post_id AND c.is_deleted = FALSE
WHERE p.user_id = 'user-uuid-here'
  AND p.is_deleted = FALSE
GROUP BY p.id
ORDER BY p.created_at DESC;
```

### Get Unread Notifications

```sql
SELECT n.*, u.username, u.avatar_url
FROM notifications n
JOIN users u ON n.actor_id = u.id
WHERE n.user_id = 'user-uuid-here'
  AND n.is_read = FALSE
ORDER BY n.created_at DESC
LIMIT 20;
```

### Get Conversation Messages

```sql
SELECT m.*, u.username, u.avatar_url
FROM messages m
JOIN users u ON m.sender_id = u.id
WHERE m.conversation_id = 'conversation-uuid-here'
  AND m.is_deleted = FALSE
ORDER BY m.created_at ASC;
```

### Get User's Conversations

```sql
SELECT c.*,
       CASE 
           WHEN c.user1_id = 'user-uuid-here' THEN u2.username
           ELSE u1.username
       END as other_user_username,
       CASE 
           WHEN c.user1_id = 'user-uuid-here' THEN u2.avatar_url
           ELSE u1.avatar_url
       END as other_user_avatar
FROM conversations c
JOIN users u1 ON c.user1_id = u1.id
JOIN users u2 ON c.user2_id = u2.id
WHERE (c.user1_id = 'user-uuid-here' AND c.user1_deleted_at IS NULL)
   OR (c.user2_id = 'user-uuid-here' AND c.user2_deleted_at IS NULL)
ORDER BY c.last_message_at DESC;
```

### Get Post Comments (with Replies)

```sql
SELECT c.*, u.username, u.avatar_url
FROM comments c
JOIN users u ON c.user_id = u.id
WHERE c.post_id = 'post-uuid-here'
  AND c.is_deleted = FALSE
ORDER BY c.created_at ASC;
```

## Using SQLAlchemy Models

### Installation

```bash
pip install sqlalchemy psycopg2-binary
```

### Basic Usage

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, User, Post, Like, Follow

# Create engine
engine = create_engine('postgresql://user:password@localhost/social_network')
SessionLocal = sessionmaker(bind=engine)

# Create tables (run once)
Base.metadata.create_all(engine)

# Create a user
db = SessionLocal()
new_user = User(
    username='johndoe',
    email='john@example.com',
    password_hash='hashed_password_here',
    bio='Marine enthusiast'
)
db.add(new_user)
db.commit()
db.refresh(new_user)

# Create a post
new_post = Post(
    user_id=new_user.id,
    content='Just finished a great voyage!'
)
db.add(new_post)
db.commit()

# Get user timeline
user_id = new_user.id
followed_posts = db.query(Post)\
    .join(Follow, Follow.following_id == Post.user_id)\
    .filter(Follow.follower_id == user_id)\
    .filter(Post.is_deleted == False)\
    .order_by(Post.created_at.desc())\
    .limit(20)\
    .all()

db.close()
```

### FastAPI Integration Example

```python
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from models import Base, User, Post
from database import SessionLocal, engine

app = FastAPI()

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/users/")
def create_user(username: str, email: str, password_hash: str, db: Session = Depends(get_db)):
    user = User(username=username, email=email, password_hash=password_hash)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@app.get("/users/{user_id}/timeline")
def get_timeline(user_id: str, db: Session = Depends(get_db)):
    posts = db.query(Post)\
        .join(Follow, Follow.following_id == Post.user_id)\
        .filter(Follow.follower_id == user_id)\
        .filter(Post.is_deleted == False)\
        .order_by(Post.created_at.desc())\
        .limit(20)\
        .all()
    return posts
```

## Cascading Deletes

The schema implements cascading deletes to maintain data integrity:

- **User deleted** → All their posts, comments, likes, follows, messages, and notifications are deleted
- **Post deleted** → All likes and comments on the post are deleted
- **Comment deleted** → All nested replies are deleted
- **Conversation deleted** → All messages in the conversation are deleted

## Notification Triggers

The database automatically creates notifications via triggers:

- **Like created** → Notification to post owner (if not self-like)
- **Comment created** → Notification to post owner and comment author (if reply)
- **Follow created** → Notification to the followed user
- **Message sent** → Update conversation timestamp

## Indexes

All critical queries are optimized with indexes:

- User lookups (username, email)
- Timeline generation (user_id + created_at)
- Like/comment counts (post_id)
- Notification feeds (user_id + created_at)
- Message history (conversation_id + created_at)

See `schema.sql` for complete index definitions.

## Scaling Considerations

For detailed scaling strategies, see `scaling_guide.md`.

**Key Points:**
- Start with on-the-fly timeline generation
- Use Redis for caching hot data
- Add read replicas when read QPS > 5K
- Consider partitioning when tables exceed 50GB
- Sharding may be needed at >1M users

## Performance Targets

- Timeline generation: <50ms (P95)
- Post creation: <10ms
- Like/comment: <5ms
- Notification fetch: <20ms

## Security Considerations

1. **Password Hashing**: Use bcrypt or Argon2 (not plain text)
2. **SQL Injection**: Always use parameterized queries
3. **Input Validation**: Validate all user inputs
4. **Rate Limiting**: Implement rate limits for API endpoints
5. **Encryption**: Consider encrypting sensitive message content

## Testing

### Sample Data

```sql
-- Create test users
INSERT INTO users (username, email, password_hash) VALUES
('alice', 'alice@example.com', 'hash1'),
('bob', 'bob@example.com', 'hash2'),
('charlie', 'charlie@example.com', 'hash3');

-- Create test posts
INSERT INTO posts (user_id, content) 
SELECT id, 'My first post!' FROM users WHERE username = 'alice';

-- Create follow relationship
INSERT INTO follows (follower_id, following_id)
SELECT 
    (SELECT id FROM users WHERE username = 'bob'),
    (SELECT id FROM users WHERE username = 'alice');
```

## Maintenance

### Regular Maintenance Tasks

1. **Vacuum**: Run `VACUUM ANALYZE` daily on high-traffic tables
2. **Monitor**: Check `pg_stat_user_tables` for bloat
3. **Backup**: Daily backups with point-in-time recovery
4. **Index Maintenance**: Rebuild indexes quarterly if needed

### Monitoring Queries

```sql
-- Check table sizes
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Check index usage
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes
ORDER BY idx_scan ASC;
```

## License

This schema is provided as-is for educational and development purposes.

## Support

For questions or issues:
1. Review `scaling_guide.md` for performance optimization
2. Check PostgreSQL documentation for advanced features
3. Monitor query performance with `pg_stat_statements`
