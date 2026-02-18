-- =====================================================
-- Social Network Database Schema
-- PostgreSQL Database Design
-- =====================================================

-- Enable UUID extension for generating unique IDs
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =====================================================
-- 1. USERS TABLE
-- =====================================================
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    bio TEXT,
    avatar_url VARCHAR(500),
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TIMESTAMP WITH TIME ZONE
);

-- Indexes for users
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_created_at ON users(created_at DESC);

-- =====================================================
-- 2. POSTS TABLE
-- =====================================================
CREATE TABLE posts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    image_url VARCHAR(500),
    video_url VARCHAR(500),
    is_deleted BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT posts_content_check CHECK (char_length(content) > 0),
    CONSTRAINT posts_media_check CHECK (
        image_url IS NOT NULL OR 
        video_url IS NOT NULL OR 
        char_length(content) > 0
    )
);

-- Indexes for posts
CREATE INDEX idx_posts_user_id ON posts(user_id, created_at DESC);
CREATE INDEX idx_posts_created_at ON posts(created_at DESC);
CREATE INDEX idx_posts_user_active ON posts(user_id, is_deleted) WHERE is_deleted = FALSE;

-- =====================================================
-- 3. LIKES TABLE (Many-to-Many: Users <-> Posts)
-- =====================================================
CREATE TABLE likes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    post_id UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Ensure a user can only like a post once
    UNIQUE(user_id, post_id)
);

-- Indexes for likes
CREATE INDEX idx_likes_post_id ON likes(post_id, created_at DESC);
CREATE INDEX idx_likes_user_id ON likes(user_id, created_at DESC);
CREATE INDEX idx_likes_user_post ON likes(user_id, post_id);

-- =====================================================
-- 4. COMMENTS TABLE
-- =====================================================
CREATE TABLE comments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    post_id UUID NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    parent_id UUID REFERENCES comments(id) ON DELETE CASCADE, -- For nested comments/replies
    content TEXT NOT NULL,
    is_deleted BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT comments_content_check CHECK (char_length(content) > 0)
);

-- Indexes for comments
CREATE INDEX idx_comments_post_id ON comments(post_id, created_at ASC);
CREATE INDEX idx_comments_user_id ON comments(user_id, created_at DESC);
CREATE INDEX idx_comments_parent_id ON comments(parent_id) WHERE parent_id IS NOT NULL;
CREATE INDEX idx_comments_post_active ON comments(post_id, is_deleted) WHERE is_deleted = FALSE;

-- =====================================================
-- 5. FOLLOWS TABLE (Many-to-Many: Users <-> Users)
-- =====================================================
CREATE TABLE follows (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    follower_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    following_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Ensure a user can't follow themselves
    CONSTRAINT follows_no_self_follow CHECK (follower_id != following_id),
    -- Ensure a user can only follow another user once
    UNIQUE(follower_id, following_id)
);

-- Indexes for follows
CREATE INDEX idx_follows_follower_id ON follows(follower_id, created_at DESC);
CREATE INDEX idx_follows_following_id ON follows(following_id, created_at DESC);
CREATE INDEX idx_follows_follower_following ON follows(follower_id, following_id);

-- =====================================================
-- 6. CONVERSATIONS TABLE (Private Messaging)
-- =====================================================
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user1_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    user2_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    last_message_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    user1_deleted_at TIMESTAMP WITH TIME ZONE,
    user2_deleted_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Ensure user1_id < user2_id for easier querying (prevent duplicate conversations)
    CONSTRAINT conversations_user_order CHECK (user1_id < user2_id),
    UNIQUE(user1_id, user2_id)
);

-- Indexes for conversations
CREATE INDEX idx_conversations_user1 ON conversations(user1_id, last_message_at DESC) 
    WHERE user1_deleted_at IS NULL;
CREATE INDEX idx_conversations_user2 ON conversations(user2_id, last_message_at DESC) 
    WHERE user2_deleted_at IS NULL;
CREATE INDEX idx_conversations_last_message ON conversations(last_message_at DESC);

-- =====================================================
-- 7. MESSAGES TABLE (Private Messages within Conversations)
-- =====================================================
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    sender_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    read_at TIMESTAMP WITH TIME ZONE,
    is_deleted BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT messages_content_check CHECK (char_length(content) > 0)
);

-- Indexes for messages
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id, created_at ASC);
CREATE INDEX idx_messages_sender_id ON messages(sender_id, created_at DESC);
CREATE INDEX idx_messages_unread ON messages(conversation_id, is_read, created_at DESC) 
    WHERE is_read = FALSE AND is_deleted = FALSE;

-- =====================================================
-- 8. NOTIFICATIONS TABLE
-- =====================================================
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type VARCHAR(50) NOT NULL, -- 'like', 'comment', 'follow', 'message', etc.
    actor_id UUID REFERENCES users(id) ON DELETE CASCADE, -- User who triggered the notification
    target_type VARCHAR(50), -- 'post', 'comment', 'user', 'message', etc.
    target_id UUID, -- ID of the target entity (post_id, comment_id, etc.)
    is_read BOOLEAN DEFAULT FALSE,
    read_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT notifications_type_check CHECK (
        type IN ('like', 'comment', 'follow', 'message', 'mention', 'reply')
    )
);

-- Indexes for notifications
CREATE INDEX idx_notifications_user_id ON notifications(user_id, created_at DESC);
CREATE INDEX idx_notifications_user_unread ON notifications(user_id, is_read, created_at DESC) 
    WHERE is_read = FALSE;
CREATE INDEX idx_notifications_actor_id ON notifications(actor_id);
CREATE INDEX idx_notifications_target ON notifications(target_type, target_id);

-- =====================================================
-- TRIGGERS FOR UPDATED_AT TIMESTAMPS
-- =====================================================

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply trigger to tables with updated_at
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_posts_updated_at BEFORE UPDATE ON posts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_comments_updated_at BEFORE UPDATE ON comments
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =====================================================
-- TRIGGERS FOR NOTIFICATIONS
-- =====================================================

-- Function to create notification on like
CREATE OR REPLACE FUNCTION create_like_notification()
RETURNS TRIGGER AS $$
DECLARE
    post_owner_id UUID;
BEGIN
    -- Get the post owner (excluding self-likes)
    SELECT user_id INTO post_owner_id FROM posts WHERE id = NEW.post_id;
    
    IF post_owner_id != NEW.user_id THEN
        INSERT INTO notifications (user_id, type, actor_id, target_type, target_id)
        VALUES (post_owner_id, 'like', NEW.user_id, 'post', NEW.post_id);
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_like_notification AFTER INSERT ON likes
    FOR EACH ROW EXECUTE FUNCTION create_like_notification();

-- Function to create notification on comment
CREATE OR REPLACE FUNCTION create_comment_notification()
RETURNS TRIGGER AS $$
DECLARE
    post_owner_id UUID;
    parent_comment_user_id UUID;
BEGIN
    -- Get the post owner
    SELECT user_id INTO post_owner_id FROM posts WHERE id = NEW.post_id;
    
    -- If it's a reply to a comment, notify the comment author
    IF NEW.parent_id IS NOT NULL THEN
        SELECT user_id INTO parent_comment_user_id FROM comments WHERE id = NEW.parent_id;
        
        IF parent_comment_user_id IS NOT NULL AND parent_comment_user_id != NEW.user_id THEN
            INSERT INTO notifications (user_id, type, actor_id, target_type, target_id)
            VALUES (parent_comment_user_id, 'reply', NEW.user_id, 'comment', NEW.id);
        END IF;
    END IF;
    
    -- Notify post owner (if not the commenter and not already notified above)
    IF post_owner_id != NEW.user_id AND 
       (NEW.parent_id IS NULL OR parent_comment_user_id != post_owner_id) THEN
        INSERT INTO notifications (user_id, type, actor_id, target_type, target_id)
        VALUES (post_owner_id, 'comment', NEW.user_id, 'post', NEW.post_id);
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_comment_notification AFTER INSERT ON comments
    FOR EACH ROW EXECUTE FUNCTION create_comment_notification();

-- Function to create notification on follow
CREATE OR REPLACE FUNCTION create_follow_notification()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO notifications (user_id, type, actor_id, target_type, target_id)
    VALUES (NEW.following_id, 'follow', NEW.follower_id, 'user', NEW.follower_id);
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_follow_notification AFTER INSERT ON follows
    FOR EACH ROW EXECUTE FUNCTION create_follow_notification();

-- Function to update conversation last_message_at
CREATE OR REPLACE FUNCTION update_conversation_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE conversations 
    SET last_message_at = NEW.created_at 
    WHERE id = NEW.conversation_id;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_conversation_timestamp AFTER INSERT ON messages
    FOR EACH ROW EXECUTE FUNCTION update_conversation_timestamp();

-- =====================================================
-- VIEWS FOR COMMON QUERIES
-- =====================================================

-- View for user timeline (posts from followed users)
CREATE OR REPLACE VIEW user_timeline AS
SELECT 
    p.*,
    u.username,
    u.avatar_url as user_avatar_url,
    COUNT(DISTINCT l.id) as like_count,
    COUNT(DISTINCT c.id) as comment_count,
    BOOL_OR(l.user_id = CURRENT_USER::UUID) as is_liked_by_current_user
FROM posts p
JOIN users u ON p.user_id = u.id
LEFT JOIN likes l ON p.id = l.post_id
LEFT JOIN comments c ON p.id = c.post_id AND c.is_deleted = FALSE
WHERE p.is_deleted = FALSE
GROUP BY p.id, u.username, u.avatar_url;

-- View for user stats
CREATE OR REPLACE VIEW user_stats AS
SELECT 
    u.id as user_id,
    u.username,
    COUNT(DISTINCT p.id) as post_count,
    COUNT(DISTINCT f1.following_id) as following_count,
    COUNT(DISTINCT f2.follower_id) as follower_count
FROM users u
LEFT JOIN posts p ON u.id = p.user_id AND p.is_deleted = FALSE
LEFT JOIN follows f1 ON u.id = f1.follower_id
LEFT JOIN follows f2 ON u.id = f2.following_id
GROUP BY u.id, u.username;
