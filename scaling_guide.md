# Database Scaling Guide for Social Network

## Current Design Considerations

### Timeline Generation Strategy

**Recommendation: Generate on-the-fly initially**

**Why:**
- Simpler implementation and maintenance
- Real-time data (always up-to-date)
- Lower storage costs
- Easier to handle edge cases (deleted posts, privacy changes)

**Query Pattern:**
```sql
-- Get timeline for user (posts from followed users)
SELECT p.*, u.username, u.avatar_url
FROM posts p
JOIN users u ON p.user_id = u.id
JOIN follows f ON f.following_id = p.user_id
WHERE f.follower_id = :user_id
  AND p.is_deleted = FALSE
ORDER BY p.created_at DESC
LIMIT 20 OFFSET :offset;
```

**When to switch to precomputed timelines:**
- When timeline generation becomes a bottleneck (>100ms for most users)
- When you have >100K active users
- When average user follows >500 accounts

**Precomputed Timeline Approach:**
- Store timeline entries in a `timeline_entries` table
- Use background jobs to populate timelines when:
  - User creates a post (add to all followers' timelines)
  - User follows someone (backfill recent posts)
  - User unfollows (remove their posts)
- Use Redis for hot timeline caching (last 50 posts)

---

## Indexing Strategy

### Current Indexes (Already Implemented)

**Critical Indexes:**
1. `idx_posts_user_id` - User profile posts
2. `idx_follows_follower_id` - Timeline generation
3. `idx_likes_post_id` - Like counts
4. `idx_comments_post_id` - Comment threads
5. `idx_notifications_user_unread` - Notification feed
6. `idx_messages_conversation_id` - Message history

### Additional Indexes for Scale

```sql
-- Composite index for timeline queries (if not using precomputed)
CREATE INDEX idx_posts_timeline ON posts(user_id, created_at DESC, is_deleted) 
WHERE is_deleted = FALSE;

-- Partial index for active conversations
CREATE INDEX idx_conversations_active ON conversations(user1_id, user2_id, last_message_at DESC)
WHERE user1_deleted_at IS NULL AND user2_deleted_at IS NULL;

-- Covering index for notification counts
CREATE INDEX idx_notifications_count ON notifications(user_id, is_read, created_at DESC)
WHERE is_read = FALSE;
```

---

## Partitioning Strategy (Future)

### When to Partition

**PostgreSQL Partitioning:**
- Consider when tables exceed **50-100 million rows**
- Partition by `created_at` (time-based) for:
  - `posts`
  - `notifications`
  - `messages`
  - `likes`

**Example Partitioning:**
```sql
-- Partition posts by month
CREATE TABLE posts (
    -- columns...
) PARTITION BY RANGE (created_at);

CREATE TABLE posts_2024_01 PARTITION OF posts
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');

CREATE TABLE posts_2024_02 PARTITION OF posts
    FOR VALUES FROM ('2024-02-01') TO ('2024-03-01');
```

**Benefits:**
- Faster queries (only scan relevant partitions)
- Easier data archival (drop old partitions)
- Better maintenance (VACUUM, REINDEX per partition)

---

## Sharding Strategy (Future)

### When to Shard

**Consider sharding when:**
- Database size > 500GB
- Single database can't handle write load
- Geographic distribution needed

**Sharding Approaches:**

1. **User-based Sharding**
   - Shard by `user_id` hash
   - All user data (posts, likes, comments) on same shard
   - Cross-shard queries needed for timeline

2. **Geographic Sharding**
   - Shard by region/country
   - Lower latency for local users
   - Complex for global features

3. **Hybrid Approach**
   - User data sharded by user_id
   - Timeline data replicated/denormalized
   - Use read replicas for timeline queries

---

## Caching Strategy

### Redis Usage

**Session Data:**
- User sessions: `session:{session_id}` → user data
- TTL: 7 days

**Hot Data:**
- User profiles: `user:{user_id}` → profile data
- TTL: 1 hour
- Invalidate on profile update

**Timeline Cache:**
- `timeline:{user_id}` → list of post IDs (last 50)
- TTL: 5 minutes
- Invalidate when:
  - User follows/unfollows
  - Followed user creates post

**Counters:**
- `likes:{post_id}` → like count
- `comments:{post_id}` → comment count
- `followers:{user_id}` → follower count
- Use Redis INCR/DECR
- Sync to DB periodically (every 5 minutes)

**Notification Feed:**
- `notifications:{user_id}` → list of notification IDs
- TTL: 10 minutes
- Invalidate on new notification

---

## Query Optimization Tips

### Timeline Query Optimization

**Current Approach (On-the-fly):**
```sql
-- Optimized timeline query
WITH followed_users AS (
    SELECT following_id FROM follows WHERE follower_id = :user_id
)
SELECT 
    p.id, p.content, p.created_at,
    u.username, u.avatar_url,
    COUNT(DISTINCT l.id) as like_count,
    COUNT(DISTINCT c.id) as comment_count
FROM posts p
JOIN followed_users fu ON p.user_id = fu.following_id
JOIN users u ON p.user_id = u.id
LEFT JOIN likes l ON p.id = l.post_id
LEFT JOIN comments c ON p.id = c.post_id AND c.is_deleted = FALSE
WHERE p.is_deleted = FALSE
GROUP BY p.id, u.username, u.avatar_url
ORDER BY p.created_at DESC
LIMIT 20;
```

**Optimizations:**
- Use CTE for followed users (cached)
- Limit JOINs (prefer LEFT JOIN for optional data)
- Use covering indexes
- Consider materialized views for heavy queries

### Notification Query Optimization

```sql
-- Get unread notifications
SELECT n.*, u.username, u.avatar_url
FROM notifications n
JOIN users u ON n.actor_id = u.id
WHERE n.user_id = :user_id
  AND n.is_read = FALSE
ORDER BY n.created_at DESC
LIMIT 20;
```

**Optimization:**
- Use partial index (`WHERE is_read = FALSE`)
- Consider pagination with cursor-based approach
- Cache notification counts in Redis

---

## Database Maintenance

### Vacuum and Analyze

**Schedule:**
- Daily: `VACUUM ANALYZE` on high-traffic tables
- Weekly: `VACUUM FULL` on low-traffic tables
- Monitor: `pg_stat_user_tables` for bloat

**Auto-vacuum Configuration:**
```sql
ALTER TABLE posts SET (
    autovacuum_vacuum_scale_factor = 0.1,
    autovacuum_analyze_scale_factor = 0.05
);
```

### Archival Strategy

**Old Data:**
- Archive posts older than 2 years to cold storage
- Keep notifications for 90 days, then archive
- Keep read messages for 1 year, then archive

**Implementation:**
- Use partitioning for easy archival
- Move old partitions to separate tablespace
- Consider S3/object storage for very old data

---

## Monitoring and Metrics

### Key Metrics to Monitor

1. **Query Performance:**
   - P95/P99 query times
   - Slow query log (>100ms)
   - Index usage statistics

2. **Database Health:**
   - Connection pool usage
   - Lock contention
   - Replication lag (if using replicas)

3. **Growth Metrics:**
   - Table sizes
   - Index sizes
   - Row counts per table

### Recommended Tools

- **pg_stat_statements** - Query performance
- **pgBadger** - Log analysis
- **Prometheus + Grafana** - Metrics visualization
- **pgAdmin** - Database management

---

## Migration Path

### Phase 1: Current (0-10K users)
- Single PostgreSQL instance
- On-the-fly timeline generation
- Basic indexing
- Redis for sessions and hot data

### Phase 2: Growth (10K-100K users)
- Add read replicas for timeline queries
- Implement Redis caching for timelines
- Add covering indexes
- Monitor and optimize slow queries

### Phase 3: Scale (100K-1M users)
- Consider precomputed timelines
- Implement partitioning for large tables
- Add connection pooling (PgBouncer)
- Consider sharding if needed

### Phase 4: Enterprise (>1M users)
- Full sharding implementation
- Multi-region replication
- Advanced caching strategies
- Data archival pipeline

---

## Performance Benchmarks

### Target Metrics

**Query Performance:**
- Timeline generation: <50ms (P95)
- Post creation: <10ms
- Like/comment: <5ms
- Notification fetch: <20ms

**Database Capacity:**
- Support 10K concurrent users
- Handle 1K writes/second
- Handle 10K reads/second

**Scaling Thresholds:**
- Add read replica when: Read QPS > 5K
- Add partitioning when: Table size > 50GB
- Consider sharding when: Database size > 500GB

---

## Additional Recommendations

1. **Use Connection Pooling:**
   - PgBouncer for connection management
   - Pool size: 20-50 connections per app instance

2. **Read Replicas:**
   - Use for timeline queries (read-heavy)
   - Keep primary for writes
   - Monitor replication lag

3. **Background Jobs:**
   - Use Celery/RQ for async tasks
   - Notification delivery
   - Timeline precomputation
   - Data archival

4. **Database Version:**
   - Use PostgreSQL 14+ for better performance
   - Enable `jit = on` for complex queries
   - Tune `shared_buffers`, `work_mem` based on RAM

5. **Security:**
   - Use prepared statements (prevent SQL injection)
   - Row-level security for multi-tenant scenarios
   - Encrypt sensitive data (passwords, messages)
   - Regular security audits
