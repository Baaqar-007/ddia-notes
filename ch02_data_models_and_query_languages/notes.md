# Chapter 2: Data Models and Query Languages — Condensed Reference

Data models are arguably the most critical aspect of software development because they dictate not only how we write our code, but also how we conceptualize the problems we are solving [68]. Most complex applications are built by stacking layers of data models, where each layer hides the lower-level mechanics with a clean abstraction (e.g., real-world entities mapped to application objects, mapped to database tables, mapped to disk bytes, mapped to hardware states) [69, 70]. Selecting an inappropriate data model leads to friction, poor performance, and awkward code [71].

---

## 1. Relational vs. Document Models

For decades, the **relational model** (proposed by Edgar Codd in 1970) has dominated: organizing data into *relations* (tables) of *tuples* (rows) [72]. However, the rise of NoSQL and **polyglot persistence** has introduced the **document model** to solve specific problems [73].

### The Impedance Mismatch & Locality
*   **Object-Relational Friction:** Modern object-oriented languages require an awkward translation layer (ORM frameworks like Hibernate or ActiveRecord) to map nested application objects into flat relational tables [73, 74]. This process is known as **shredding** [74, 91].
*   **Data Locality:** Storing a self-contained entity (e.g., a user profile) as a JSON document reduces this friction [75, 77]. Since the document is stored as a continuous byte sequence (BSON/JSON/XML), the database can fetch the entire tree in a single disk seek, avoiding multiple index lookups or complex multi-way relational joins [78, 96].
*   **Locality Trade-offs:** This locality advantage only applies if the application frequently needs to access the entire document [97]. On updates, the entire document must usually be rewritten, meaning documents should be kept relatively small [97]. 

### Relationships & Duplication
*   **Normalization (Many-to-One):** Standardizing fields (e.g., using a standardized region ID rather than duplicating the string "Greater Seattle Area") removes duplication [79, 80]. This minimizes write overhead and avoids consistency anomalies when names change [80, 81].
*   **Document Join Weakness:** Normalization introduces many-to-one links, which do not fit naturally in a document tree [82]. Document databases typically have weak or no support for joins, shifting this work to application-level queries (which are slower and increase application complexity) [82, 93].
*   **Many-to-Many Relationships:** When data is highly interconnected (e.g., users linking to organization entities, or writing recommendations), the document model becomes highly cumbersome and less appealing [83, 84, 85, 93].

### Historical Context: IMS vs. CODASYL
*   **Hierarchical Model (IMS):** Represented all data as a strict tree of nested records [86]. Like modern document databases, it struggled heavily with many-to-many relationships [85, 86].
*   **Network Model (CODASYL):** Solved this by allowing multiple parents, but represented links as physical disk pointers (access paths) [86, 87]. This forced programmers to manually navigate paths in their heads; any schema change required rewriting fragile traversal code [87].
*   **Relational Victory:** Edgar Codd solved this by laying all data flat in tables (no nested pointer labyrinths) and letting a declarative query engine (SQL) and optimizer dynamically determine the best access paths [88].
*   **Modern Equivalence:** Today's document databases are *not* returning to CODASYL [89]. Many-to-many relationships are resolved using unique IDs (document references) at read time rather than physical disk pointers [89].

### Schemas: Write vs. Read
*   **Schema-on-Write (Relational):** Statically typed; structure is explicitly declared and validated on write, requiring schema migrations (e.g., `ALTER TABLE`) [90, 94].
*   **Schema-on-Read (Document):** Dynamically typed; database does not enforce structure, allowing heterogeneous data to coexist [90, 95]. Application code handles the data structural variation on read [94, 95].

---

## 2. Query Languages: Declarative vs. Imperative

| Paradigm | Execution Style | Web Analogy | Database Example | Advantages |
| :--- | :--- | :--- | :--- | :--- |
| **Imperative** | Tells computer to execute specific operations in a precise sequence (loops, variables) [100, 102]. | JavaScript DOM Traversal [106, 107] | CODASYL navigation, custom script loops [100]. | Granular control over low-level execution logic. |
| **Declarative** | Specifies the pattern or criteria of the desired data, but not how to find it [102]. | CSS Selectors [104, 105] | SQL, Cypher, SPARQL [101, 102]. | Concise [103]; hides internal engine details [103]; easily parallelized across CPU cores [102]. |

### MapReduce & Aggregation
*   **Hybrid Execution:** MapReduce (popularized by Google) sits between imperative and declarative: the routing is parallelized, but the logic is written in custom code snippets (`map` and `reduce` functions) [109, 110].
*   **The Purist Constraint:** The `map` and `reduce` callbacks must be **pure functions** (operate only on inputs, no database queries, no side effects) [114]. This allows the database to safely reschedule and rerun them on any node during hardware failures [114].
*   **Aggregation Pipelines:** Because writing coordinated MapReduce scripts is complex, NoSQL databases have added declarative aggregation frameworks (e.g., MongoDB's aggregation pipeline) which act as SQL-like languages in JSON disguise [115, 116].

---

## 3. Graph-Like Data Models

When data connections are extremely dense and many-to-many patterns dominate, modeling data as a graph is the most natural choice [117]. A graph consists of **vertices** (nodes/entities) and **edges** (relationships/arcs) [117, 118]. Graphs offer superior **evolvability**: new edges and vertex types can be added without altering existing structures [123].

### 1. Property Graph Model (e.g., Neo4j)
*   **Vertices** have a unique ID, outgoing edges, incoming edges, and key-value properties [119].
*   **Edges** have a unique ID, a tail vertex (start), a head vertex (end), a label, and properties [119].
*   **Relational Translation:** A property graph can be modeled in a relational database with vertex and edge tables (using `json` datatypes for properties) [120]. However, traversing arbitrary depths requires extremely verbose recursive Common Table Expressions (`WITH RECURSIVE` CTEs), taking up 29 lines of SQL for a query that takes 4 lines in Cypher [130, 134].

### 2. Cypher Query Language
*   A declarative language using a visual, ASCII-art-like arrow syntax to define graph patterns: `(tail) -[:LABEL]-> (head)` [124, 126].
*   Supports recursive edge traversal with variable-length path matches (e.g., `[:WITHIN*0..]` matches a hierarchy of any depth) [126, 129].

### 3. Triple-Stores & SPARQL
*   **Triple-Store Model:** Stores all facts as simple three-part statements: **(subject, predicate, object)** [134, 135].
    *   *Subject:* The vertex ID (e.g., `_:lucy`) [135, 136].
    *   *Predicate:* An edge label (e.g., `marriedTo`) or a property key (e.g., `name`) [135].
    *   *Object:* Another vertex (e.g., `_:alain`) or a literal value (e.g., `"Lucy"`) [135, 136].
*   **Turtle Format:** A Terse syntax for writing triples, using semicolons to combine multiple predicate-objects under one subject [135, 137].
*   **Semantic Web & RDF:** RDF uses **URIs** (namespaces) for subjects, predicates, and objects to ensure that internet-wide datasets can be combined safely without naming collisions [138, 141].
*   **SPARQL:** A declarative query language for RDF triple-stores [142]. It predates Cypher, uses a very similar pattern-matching syntax, and treats properties and edges uniformly [142, 144].

### 4. Datalog
*   A declarative logic programming language that acts as the foundation for databases like Datomic [146].
*   Facts are structured as `predicate(subject, object)` [146].
*   Queries are written by defining step-by-step logic rules with the `:-` operator [148, 149].
*   Datalog is powerful for complex, recursive data because rules can be nested, combined, and safely reused across different queries [149, 153].

---

## Things to Remember While Building Systems

1.  **Match the Model to the Workload:** Use a **Document model** if your data is naturally tree-structured (one-to-many) and typically loaded together [91]. Use a **Relational model** if you have many-to-one standardized data or simple transactional patterns [90]. Use a **Graph model** if your data is highly interconnected and anything can link to everything [117, 155].
2.  **Beware of Document Nesting Depth:** If a document is deeply nested, you cannot query or refer to nested items directly without specifying brittle path indexes (reminiscent of IMS) [92].
3.  **Keep Documents Small:** Updates to a document require the entire JSON/BSON string to be rewritten [97]. Large documents incur massive serialization and disk I/O penalties on minor writes [97].
4.  **Enforce Pure Functions in MapReduce:** If you write MapReduce pipelines, keep the callbacks strictly deterministic and stateless [114]. Side-effects or external DB calls inside a mapper/reducer will break the framework's ability to recover from node crashes [114].
5.  **Audit Your Access Paths:** If you run recursive queries over relational tables, ensure you have indexes on both tail and head foreign keys to prevent sequential scans during recursion [120, 121].
