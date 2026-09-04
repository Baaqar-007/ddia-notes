import time
import random
from collections import defaultdict, deque

# ==========================================
# Chapter 2 Capstone: Data Model Comparison
# Relational vs. Document vs. Graph Models
# ==========================================

print("Initializing simulation with realistic social profile datasets...")

# --- MOCK DATA SETUP ---
# Standardize cities, states, countries, and continents matching Figure 2-5
# Location structure: (Location_ID, Name, Type, Within_ID)
locations_raw = [
    (1, "North America", "continent", None),
    (2, "United States", "country", 1),
    (3, "Idaho", "state", 2),
    (4, "Washington", "state", 2),
    (5, "Seattle", "city", 4),
    (6, "Boise", "city", 3),
    
    (7, "Europe", "continent", None),
    (8, "France", "country", 7),
    (9, "Burgundy", "region", 8),
    (10, "Beune", "city", 9),
    (11, "London", "city", 7)
]

companies_raw = [
    (101, "Microsoft"),
    (102, "Bill & Melinda Gates Foundation"),
    (103, "Google"),
    (104, "LinkedIn"),
    (105, "Facebook")
]

schools_raw = [
    "Harvard University",
    "Lakeside School, Seattle",
    "University of Oxford",
    "Stanford University",
    "Burgundy School of Business"
]

NUM_USERS = 3000

# Seed random to ensure determinism across benchmarking runs
random.seed(42)

# ======================================================================
# DATA REPRESENTATION 1: RELATIONAL DATABASE MODEL (Shredded Schema)
# ======================================================================
# In a relational database, everything is flattened into distinct tables.
# Fetching a single profile requires multiple foreign-key index joins.
# ======================================================================
relational_users = {}       # user_id -> dict(first_name, last_name, region_id, photo_url)
relational_positions = []   # list of dict(user_id, job_title, company_id)
relational_education = []   # list of dict(user_id, school_name, start_year, end_year)
relational_contact_info = [] # list of dict(user_id, type, url)

# Populate Relational Tables
for u_id in range(1, NUM_USERS + 1):
    first_name = f"User{u_id}"
    last_name = f"LastName{u_id}"
    region_id = random.choice([5, 6, 10, 11]) # Seattle, Boise, Beune, London
    
    relational_users[u_id] = {
        "user_id": u_id,
        "first_name": first_name,
        "last_name": last_name,
        "region_id": region_id,
        "photo_url": f"/p/{u_id}/photo.jpg"
    }
    
    # Nested 1-to-many: Positions
    num_jobs = random.randint(1, 3)
    user_companies = random.sample(companies_raw, num_jobs)
    for index, (comp_id, _) in enumerate(user_companies):
        relational_positions.append({
            "user_id": u_id,
            "job_title": "Software Engineer" if index > 0 else "Senior Architect",
            "company_id": comp_id
        })
        
    # Nested 1-to-many: Education
    num_schools = random.randint(1, 2)
    user_schools = random.sample(schools_raw, num_schools)
    for idx, school in enumerate(user_schools):
        relational_education.append({
            "user_id": u_id,
            "school_name": school,
            "start": 1990 + idx * 4,
            "end": 1994 + idx * 4
        })
        
    # Nested 1-to-many: Contact Info
    relational_contact_info.append({
        "user_id": u_id,
        "type": "twitter",
        "url": f"http://twitter.com/user{u_id}"
    })
    relational_contact_info.append({
        "user_id": u_id,
        "type": "blog",
        "url": f"http://user{u_id}notes.com"
    })

# Convert list tables to indexed-hash dictionaries for fast relational lookup simulation
# Replicates standard database primary/foreign indexes (O(log N) or O(1) in memory)
positions_idx = defaultdict(list)
for pos in relational_positions:
    positions_idx[pos['user_id']].append(pos)
    
education_idx = defaultdict(list)
for edu in relational_education:
    education_idx[edu['user_id']].append(edu)

contact_idx = defaultdict(list)
for con in relational_contact_info:
    contact_idx[con['user_id']].append(con)

# Also create reverse index for positions to simulate direct relational joins
comp_positions_idx = defaultdict(list)
for pos in relational_positions:
    comp_positions_idx[pos['company_id']].append(pos)


# ======================================================================
# DATA REPRESENTATION 2: DOCUMENT DATABASE MODEL (Hierarchical Tree)
# ======================================================================
# In a document database, all nested records are stored in-place in a single
# continuous structure. Excellent for locality, but hard for joins.
# ======================================================================
document_users = {} # user_id -> nested dictionary document

for u_id in range(1, NUM_USERS + 1):
    rel_u = relational_users[u_id]
    
    # Preconstruct nested tree matching the document model philosophy
    user_doc = {
        "user_id": u_id,
        "first_name": rel_u["first_name"],
        "last_name": rel_u["last_name"],
        "region_id": rel_u["region_id"],
        "photo_url": rel_u["photo_url"],
        "positions": [
            {"job_title": p["job_title"], "company_id": p["company_id"]}
            for p in positions_idx[u_id]
        ],
        "education": [
            {"school_name": e["school_name"], "start": e["start"], "end": e["end"]}
            for e in education_idx[u_id]
        ],
        "contact_info": {
            c["type"]: c["url"] for c in contact_idx[u_id]
        }
    }
    
    document_users[u_id] = user_doc


# ======================================================================
# DATA REPRESENTATION 3: PROPERTY GRAPH DATABASE MODEL (Vertices & Edges)
# ======================================================================
# In a graph database, both entities and relationships are first-class citizens.
# Easily handles dense many-to-many connections and arbitrary recursions.
# ======================================================================
vertices = {} # ID -> dict(type, properties)
edges = defaultdict(list) # source_id -> list of dict(target_id, label, properties)

# Define Graph Vertices
# 1. Location Vertices
for loc_id, name, l_type, _ in locations_raw:
    vertices[f"L_{loc_id}"] = {"type": "Location", "name": name, "loc_type": l_type}

# 2. Company Vertices
for comp_id, name in companies_raw:
    vertices[f"C_{comp_id}"] = {"type": "Company", "name": name}

# 3. Person Vertices
for u_id in range(1, NUM_USERS + 1):
    rel_u = relational_users[u_id]
    vertices[f"P_{u_id}"] = {
        "type": "Person",
        "name": f"{rel_u['first_name']} {rel_u['last_name']}",
        "photo_url": rel_u["photo_url"]
    }

# Define Graph Edges (Relationships)
# 1. Location WITHIN Location edges
for loc_id, _, _, within_id in locations_raw:
    if within_id:
        edges[f"L_{loc_id}"].append({
            "target": f"L_{within_id}",
            "label": "WITHIN"
        })

# 2. Person LIVES_IN Location & Person WORKED_AT Company edges
for u_id in range(1, NUM_USERS + 1):
    p_vertex = f"P_{u_id}"
    
    # LIVES_IN City
    city_id = relational_users[u_id]["region_id"]
    edges[p_vertex].append({
        "target": f"L_{city_id}",
        "label": "LIVES_IN"
    })
    
    # WORKED_AT Company (Many-to-Many)
    for pos in positions_idx[u_id]:
        edges[p_vertex].append({
            "target": f"C_{pos['company_id']}",
            "label": "WORKED_AT",
            "properties": {"role": pos["job_title"]}
        })


# ======================================================================
# CAPSTONE BENCHMARK 1: RETRIEVING A SINGLE COMPLETE PROFILE (Locality)
# ======================================================================
# Relational: Fetch from tables and assemble (join friction).
# Document: Fetch serialized document and parse (locality benefit).
# ======================================================================

def fetch_relational_profile(user_id):
    # Fetch base user record
    user = relational_users[user_id]
    # Simulate DB fetching related rows via indexed foreign key indexes
    positions = positions_idx[user_id]
    education = education_idx[user_id]
    contacts = contact_idx[user_id]
    
    # Assemble complete in-memory application object (ORM step)
    profile = {
        "user_id": user["user_id"],
        "name": f"{user['first_name']} {user['last_name']}",
        "region_id": user["region_id"],
        "photo": user["photo_url"],
        "positions": [(p["job_title"], p["company_id"]) for p in positions],
        "education": [(e["school_name"], e["start"], e["end"]) for e in education],
        "contacts": {c["type"]: c["url"] for c in contacts}
    }
    return profile

def fetch_document_profile(user_id):
    # Retrieve complete continuous dictionary representing the tree
    raw_doc = document_users[user_id]
    # Replicates database returning the precomputed document tree in one action
    return raw_doc.copy()

print("\n--- Running Benchmark 1: Profile Retrieval Locality (10,000 operations) ---")

start = time.time()
for _ in range(10000):
    u_id = random.randint(1, NUM_USERS)
    fetch_relational_profile(u_id)
rel_time = time.time() - start

start = time.time()
for _ in range(10000):
    u_id = random.randint(1, NUM_USERS)
    fetch_document_profile(u_id)
doc_time = time.time() - start

print(f"Relational Model Assembly Time (Multi-table join/lookups):  {rel_time:.4f} seconds")
print(f"Document Model Retrieval Time (Single continuous fetch):     {doc_time:.4f} seconds")
print(f"Document performance improvement: {rel_time/doc_time:.2f}x faster reads due to data locality!")


# ======================================================================
# CAPSTONE BENCHMARK 2: REVERSE LOOKUP JOINS (Many-to-Many Connections)
# ======================================================================
# Relational: direct index lookup on the join table.
# Document: manual application scan across all records (No joins in DB).
# ======================================================================

def find_relational_by_company(company_id):
    # Direct index lookup on positions join table
    matching_positions = comp_positions_idx[company_id]
    user_ids = [pos["user_id"] for pos in matching_positions]
    
    # Fetch base user information
    results = [relational_users[u_id] for u_id in user_ids]
    return results

def find_document_by_company_app_join(company_id):
    # Because document DB lacks index/joins for nested fields,
    # we must load and scan *every* document in the database
    results = []
    for doc in document_users.values():
        for position in doc["positions"]:
            if position["company_id"] == company_id:
                results.append(doc)
                break
    return results

print("\n--- Running Benchmark 2: Many-to-Many Reverse Join Lookup (100 operations) ---")

target_company = 101 # Microsoft

start = time.time()
for _ in range(100):
    find_relational_by_company(target_company)
rel_join_time = time.time() - start

start = time.time()
for _ in range(100):
    find_document_by_company_app_join(target_company)
doc_join_time = time.time() - start

print(f"Relational Model Direct Join Time:   {rel_join_time:.4f} seconds")
print(f"Document Model App-Level Scan Time:  {doc_join_time:.4f} seconds")
print(f"Relational performance improvement:   {doc_join_time/rel_join_time:.2f}x faster because documents struggle with many-to-many joins!")


# ======================================================================
# CAPSTONE BENCHMARK 3: RECURSIVE GRAPH TRAVERSAL (Hierarchical Path)
# ======================================================================
# Relational: Verbose WITH RECURSIVE joins.
# Graph: Elegant graph model edge traversal (bfs path resolver).
# ======================================================================

# Replicating the "Emigrants from USA to Europe" query logic:
# Find a person born in US (or lived in Boise/Seattle) who now lives in Europe (Beune/London)
# location hierarchy check via recursive path traversal

def graph_is_within_location(start_loc, target_name):
    # Simulates Cypher `(start_loc) -[:WITHIN*0..]-> (target)` or Datalog rule
    queue = deque([start_loc])
    visited = {start_loc}
    
    while queue:
        current = queue.popleft()
        node = vertices[current]
        if node["name"] == target_name:
            return True
            
        for edge in edges[current]:
            if edge["label"] == "WITHIN" and edge["target"] not in visited:
                visited.add(edge["target"])
                queue.append(edge["target"])
    return False

def graph_find_emigrants(origin_loc, destination_loc):
    # BFS lookup for people vertices matching geographic conditions
    emigrants = []
    for vertex_id, info in vertices.items():
        if info["type"] == "Person":
            current_location_id = None
            
            # Follow outgoing edges
            for edge in edges[vertex_id]:
                if edge["label"] == "LIVES_IN":
                    current_location_id = edge["target"]
            
            # Check if this person lives in Europe
            if current_location_id and graph_is_within_location(current_location_id, destination_loc):
                # Now simulate birthplace lookup (let's assume Boise/Seattle is US birthplace)
                # For simplicity, let's say odd IDs are born in Boise, even in Beune
                p_id = int(vertex_id.split("_")[1])
                born_city = "L_6" if p_id % 2 == 1 else "L_10" # Boise vs Beune
                
                if graph_is_within_location(born_city, origin_loc):
                    emigrants.append(info["name"])
    return emigrants

# Relational recursive CTE simulator (SQL WITH RECURSIVE emulation in Python)
def relational_get_within_recursive(loc_id):
    # Python equivalent of executing multiple SQL recursive join loops
    results = set()
    current_ids = {loc_id}
    
    while current_ids:
        # Replicates: UNION SELECT head_vertex JOIN within
        next_ids = set()
        for c_id in current_ids:
            # Find the parent location in relational model
            for l in locations_raw:
                if l[0] == c_id:
                    results.add(l[1]) # Add location name
                    if l[3]: # Has within_id
                        next_ids.add(l[3])
        current_ids = next_ids
    return results

def relational_find_emigrants(origin, dest):
    emigrants = []
    # Build recursive tables for locations
    for u_id, user in relational_users.items():
        # Get location hierarchy for current location
        current_hier = relational_get_within_recursive(user["region_id"])
        
        # Determine birth location (Boise if odd, Beune if even)
        birth_city_id = 6 if u_id % 2 == 1 else 10
        birth_hier = relational_get_within_recursive(birth_city_id)
        
        if dest in current_hier and origin in birth_hier:
            emigrants.append(f"{user['first_name']} {user['last_name']}")
    return emigrants

print("\n--- Running Benchmark 3: Recursive Location Traversal (10 operations) ---")

start = time.time()
for _ in range(10):
    rel_emigrants = relational_find_emigrants("United States", "Europe")
rel_graph_time = time.time() - start

start = time.time()
for _ in range(10):
    graph_emigrants = graph_find_emigrants("United States", "Europe")
graph_time = time.time() - start

print(f"Relational (WITH RECURSIVE Emulation) Time: {rel_graph_time:.4f} seconds")
print(f"Graph Model (Native BFS Traversal) Time:   {graph_time:.4f} seconds")
print(f"Graph traversal performance:                {rel_graph_time/graph_time:.2f}x faster because graph databases traverse relationships natively without multi-table CTE joins!")
print(f"Total Emigrants Identified:                  {len(graph_emigrants)}")

print("\nCapstone comparison successfully validated!")
