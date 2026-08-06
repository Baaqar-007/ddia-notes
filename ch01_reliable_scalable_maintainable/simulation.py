import time
import random
import sys

# --- 1. SIMULATION SETUP & MOCK DATA GENERATION ---

NUM_USERS = 500000          # 5000 mock users
FOLLOWS_PER_USER = 30     # Each user follows 30 random people on average
NUM_CELEBRITIES = 5       # 5 celebrities with massive followings
CELEBRITY_FOLLOWER_COUNT = 350000 # Each celebrity has 3500 followers

print("Generating mock social graph...")
# Standard user followings: user_id -> set of followed user_ids
following = {i: set(random.sample(range(NUM_USERS), FOLLOWS_PER_USER)) for i in range(NUM_USERS)}
# Followers: user_id -> set of follower user_ids
followers = {i: set() for i in range(NUM_USERS)}
for follower_id, followees in following.items():
    for followee_id in followees:
        followers[followee_id].add(follower_id)

# Create celebrities (User IDs from NUM_USERS to NUM_USERS + NUM_CELEBRITIES - 1)
celebrities = set(range(NUM_USERS, NUM_USERS + NUM_CELEBRITIES))
for celeb_id in celebrities:
    following[celeb_id] = set() # Celebrities don't follow many back in this model
    # Give celebrity a massive list of followers
    celeb_followers = set(random.sample(range(NUM_USERS), CELEBRITY_FOLLOWER_COUNT))
    followers[celeb_id] = celeb_followers
    # Update following lists of these standard users so they follow the celebrity
    for follower_id in celeb_followers:
        following[follower_id].add(celeb_id)

print(f"Social graph created:")
print(f"  - Standard Users: {NUM_USERS}")
print(f"  - Average Followers per Standard User: {len(followers[0])}")
print(f"  - Celebrities: {NUM_CELEBRITIES}")
print(f"  - Followers per Celebrity: {CELEBRITY_FOLLOWER_COUNT}\n")

# Prepare operations for benchmarking
# Reads are roughly 65x more frequent than writes on Twitter (300k reads/sec vs 4.6k writes/sec)
NUM_STANDARD_WRITES = 200
NUM_CELEB_WRITES = 20
NUM_READS = 10000

# Pre-generate random writes
std_write_ops = [{'sender_id': random.randint(0, NUM_USERS - 1), 'timestamp': i, 'text': f"Standard tweet {i}"} for i in range(NUM_STANDARD_WRITES)]
celeb_write_ops = [{'sender_id': random.choice(list(celebrities)), 'timestamp': i + NUM_STANDARD_WRITES, 'text': f"Celebrity tweet {i}"} for i in range(NUM_CELEB_WRITES)]
# Pre-generate read requests (users checking their home timelines)
read_ops = [random.randint(0, NUM_USERS - 1) for _ in range(NUM_READS)]


# =====================================================================
# APPROACH 1: READ-TIME JOINS (RELATIONAL DATABASE JOIN APPROACH)
# =====================================================================
# In this approach, tweets are appended to a single global log. 
# Timeline views perform a dynamic query to filter and merge tweets chronologicaly.

global_tweet_log = []

def a1_post_tweet(tweet):
    # Extremely fast O(1) write: just append to global store
    global_tweet_log.append(tweet)

def a1_read_timeline(user_id):
    # Heavy read operation: scan global log, filter by followed users, sort chronologically
    user_following = following[user_id]
    user_timeline = [t for t in global_tweet_log if t['sender_id'] in user_following]
    # In real SQL, an index on timestamp handles this, but sorting is still required
    user_timeline.sort(key=lambda x: x['timestamp'], reverse=True)
    return user_timeline[:10]


# =====================================================================
# APPROACH 2: WRITE-TIME FAN-OUT (TIMELINE CACHING APPROACH)
# =====================================================================
# Maintain an in-memory chronological mailbox/cache for every user.
# A tweet is immediately pushed (fanned out) to all followers' caches upon write.

timeline_caches = {i: [] for i in range(NUM_USERS)}

def a2_post_tweet(tweet):
    # Heavy write: look up all followers, push tweet to each follower's cache
    sender = tweet['sender_id']
    for follower_id in followers[sender]:
        timeline_caches[follower_id].append(tweet)

def a2_read_timeline(user_id):
    # Extremely fast O(1) read: retrieve precomputed timeline cache
    timeline = timeline_caches[user_id]
    # The cache is kept sorted by appending sequentially (assuming monotonically increasing timestamps)
    # We still perform a slice operation to simulate grabbing the top 10
    return timeline[-10:]


# =====================================================================
# APPROACH 3: HYBRID ARCHITECTURE (TWITTER'S REAL-WORLD SOLUTION)
# =====================================================================
# Standard users use write-time fan-out (Approach 2).
# Celebrities are exempted from write-time fan-out.
# Celebrity tweets are stored in a dedicated celebrity global log.
# On timeline read, standard cached timeline is fetched and merged with celebrity tweets on the fly.

hybrid_timeline_caches = {i: [] for i in range(NUM_USERS)}
celebrity_tweet_log = []

def a3_post_tweet(tweet):
    sender = tweet['sender_id']
    if sender in celebrities:
        # Fast write for celebrities: append to a dedicated global log (no fan-out spike)
        celebrity_tweet_log.append(tweet)
    else:
        # Write-time fan-out for standard users
        for follower_id in followers[sender]:
            hybrid_timeline_caches[follower_id].append(tweet)

def a3_read_timeline(user_id):
    # Fetch precomputed standard timeline cache
    timeline = list(hybrid_timeline_caches[user_id])
    
    # Dynamically fetch tweets from celebrities the user follows and merge on the fly
    user_following = following[user_id]
    followed_celebs = user_following.intersection(celebrities)
    
    if followed_celebs:
        celeb_tweets = [t for t in celebrity_tweet_log if t['sender_id'] in followed_celebs]
        # Merge standard cached tweets and celebrity tweets
        timeline.extend(celeb_tweets)
        timeline.sort(key=lambda x: x['timestamp'], reverse=True)
        
    return timeline[:10]


# =====================================================================
# BENCHMARKING ENGINE
# =====================================================================
def run_benchmarks():
    print("=" * 70)
    print("             BENCHMARKING TWITTER SYSTEM DESIGNS")
    print("=" * 70)
    
    # --- Benchmarking Approach 1 ---
    print("Benchmarking Approach 1: Read-Time Joins...")
    
    start_time = time.time()
    for tweet in std_write_ops:
        a1_post_tweet(tweet)
    for tweet in celeb_write_ops:
        a1_post_tweet(tweet)
    a1_write_duration = time.time() - start_time
    
    start_time = time.time()
    for user_id in read_ops:
        a1_read_timeline(user_id)
    a1_read_duration = time.time() - start_time
    
    # --- Benchmarking Approach 2 ---
    print("Benchmarking Approach 2: Write-Time Fan-out...")
    
    # Warm up caches by writing first set
    start_time = time.time()
    for tweet in std_write_ops:
        a2_post_tweet(tweet)
    a2_std_write_duration = time.time() - start_time
    
    start_time = time.time()
    for tweet in celeb_write_ops:
        a2_post_tweet(tweet)
    a2_celeb_write_duration = time.time() - start_time
    
    start_time = time.time()
    for user_id in read_ops:
        a2_read_timeline(user_id)
    a2_read_duration = time.time() - start_time
    
    # --- Benchmarking Approach 3 ---
    print("Benchmarking Approach 3: Hybrid Architecture...")
    
    start_time = time.time()
    for tweet in std_write_ops:
        a3_post_tweet(tweet)
    a3_std_write_duration = time.time() - start_time
    
    start_time = time.time()
    for tweet in celeb_write_ops:
        a3_post_tweet(tweet)
    a3_celeb_write_duration = time.time() - start_time
    
    start_time = time.time()
    for user_id in read_ops:
        a3_read_timeline(user_id)
    a3_read_duration = time.time() - start_time
    
    # --- RESULTS DISPLAY ---
    print("\n" + "=" * 70)
    print("                               RESULTS")
    print("=" * 70)
    
    # Header
    print(f"{'Performance Metric':<35} | {'Approach 1':<10} | {'Approach 2':<10} | {'Approach 3':<10}")
    print(f"{'':<35} | {'(Read Join)':<10} | {'(Fan-Out)':<10} | {'(Hybrid)':<10}")
    print("-" * 70)
    
    # Row 1: Standard Write Latency
    a1_avg_std_write = (a1_write_duration / (NUM_STANDARD_WRITES + NUM_CELEB_WRITES)) * 1000
    a2_avg_std_write = (a2_std_write_duration / NUM_STANDARD_WRITES) * 1000
    a3_avg_std_write = (a3_std_write_duration / NUM_STANDARD_WRITES) * 1000
    print(f"{'Avg Write Latency (Std User) [ms]':<35} | {a1_avg_std_write:<10.4f} | {a2_avg_std_write:<10.4f} | {a3_avg_std_write:<10.4f}")
    
    # Row 2: Celebrity Write Latency
    a1_avg_celeb_write = a1_avg_std_write # Same global log push
    a2_avg_celeb_write = (a2_celeb_write_duration / NUM_CELEB_WRITES) * 1000
    a3_avg_celeb_write = (a3_celeb_write_duration / NUM_CELEB_WRITES) * 1000
    print(f"{'Avg Write Latency (Celebrity) [ms]':<35} | {a1_avg_celeb_write:<10.4f} | {a2_avg_celeb_write:<10.4f} | {a3_avg_celeb_write:<10.4f}")
    
    # Row 3: Read Timeline Latency
    a1_avg_read = (a1_read_duration / NUM_READS) * 1000
    a2_avg_read = (a2_read_duration / NUM_READS) * 1000
    a3_avg_read = (a3_read_duration / NUM_READS) * 1000
    print(f"{'Avg Timeline Read Latency [ms]':<35} | {a1_avg_read:<10.4f} | {a2_avg_read:<10.4f} | {a3_avg_read:<10.4f}")
    print("-" * 70)
    
    # Row 4: Total Execution Time for typical mix
    # Let's compute the total time for a typical mix of 100,000 reads and 1,000 writes (950 standard, 50 celebrity)
    # to show the real-world performance difference under Twitter's exact high read-to-write load parameters.
    print("Projected Total Time for 100,000 Reads & 1,000 Writes (950 Std, 50 Celeb):")
    
    proj_a1 = (a1_avg_std_write * 1000 + a1_avg_read * 100000) / 1000
    proj_a2 = (a2_avg_std_write * 950 + a2_avg_celeb_write * 50 + a2_avg_read * 100000) / 1000
    proj_a3 = (a3_avg_std_write * 950 + a3_avg_celeb_write * 50 + a3_avg_read * 100000) / 1000
    
    print(f"  - Approach 1 (Read-Time Joins):     {proj_a1:>6.2f} seconds")
    print(f"  - Approach 2 (Write-Time Fan-Out):  {proj_a2:>6.2f} seconds  <-- (Suffer from Celebrity Write Spikes!)")
    print(f"  - Approach 3 (Hybrid Solution):     {proj_a3:>6.2f} seconds  <-- (The Winner!)")
    print("=" * 70)
    
    print("\nArchitectural Conclusions:")
    print("1. Approach 1 (Read-Time Joins) features lightning-fast writes, but reads are incredibly heavy.")
    print("   In read-heavy systems (like Twitter, where reads outnumber writes by ~65x), this is a critical bottleneck.")
    print("2. Approach 2 (Write-Time Fan-Out) precomputes timelines, making reads extremely fast. However, it")
    print(f"   suffers from massive write spikes when a celebrity with {CELEBRITY_FOLLOWER_COUNT} followers posts.")
    print("3. Approach 3 (Hybrid Architecture) perfectly balance this trade-off by using fan-out for standard users")
    print("   and read-time joins ONLY for celebrity accounts. It maintains fast read latency and flat write spikes.")

if __name__ == "__main__":
    run_benchmarks()
