# Chapter 2: Data Models and Query Languages — Condensed Reference

Data models drive both code architecture and problem conceptualization. Complex applications stack these models in layers, each hiding lower-level mechanics via clean abstractions (e.g., real-world entities → application objects → database tables → disk bytes → hardware states). Choosing the wrong model causes friction, awkward code, and poor performance.

## Relational vs. Document Models

*   **Relational Model:** Dominant since 1970 (Edgar Codd). Organizes data into relations (tables) of tuples (rows).
*   **Document Model:** Emerged with NoSQL and polyglot persistence to address specific structural needs.

**Impedance Mismatch & Locality**
*   **Object-Relational Friction:** OOP languages require ORMs to map nested objects to flat tables (a process called "shredding").
*   **Data Locality:** Storing entities (like user profiles) as JSON/BSON documents reduces this friction. Fetching a full document requires just one disk seek, avoiding complex multi-table joins.
*   **Trade-offs:** Locality only helps if the application frequently accesses the *entire* document. Because updates usually rewrite the whole file, documents should be kept small.

**Relationships & Duplication**
*   **Normalization (Many-to-One):** Standardizing data (e.g., a single Region ID instead of duplicating text) prevents duplication, minimizes write overhead, and prevents inconsistencies.
*   **Document Join Weakness:** Document databases struggle with many-to-one links. Lacking strong join support, they shift workload to application-level queries, slowing performance.
*   **Many-to-Many:** Highly interconnected data makes the document model cumbersome.

**Historical Context (IMS vs. CODASYL)**
*   **Hierarchical (IMS):** Strict tree structures. Struggled with many-to-many relationships (similar to modern document DBs).
*   **Network (CODASYL):** Allowed multiple parents via physical disk pointers. Extremely fragile; schema changes required rewriting traversal code.
*   **Relational Victory:** Flattened data into tables without pointers. SQL and optimizers dynamically find the best access paths.
*   **Modern Contrast:** Today's document DBs use unique IDs for links at read time, avoiding fragile physical pointers.

**Schemas (Write vs. Read)**
*   **Schema-on-Write (Relational):** Explicitly declared, statically typed, validated on write. Requires migrations (e.g., `ALTER TABLE`).
*   **Schema-on-Read (Document):** Dynamically typed. The database doesn't enforce structure; application code handles variations on read.

---

## Query Languages: Declarative vs. Imperative

| Paradigm | Execution Style | Web Analogy | Database Example | Advantages |
| :--- | :--- | :--- | :--- | :--- |
| **Imperative** | Explicit, step-by-step operations (loops, variables). | JavaScript DOM Traversal | CODASYL navigation, custom scripts. | Granular control over low-level execution logic. |
| **Declarative** | Specifies *what* data to get, not *how* to get it. | CSS Selectors | SQL, Cypher, SPARQL. | Concise; hides engine details; highly parallelizable. |

**MapReduce & Aggregation**
*   **Hybrid Execution:** MapReduce parallelizes routing but uses imperative custom code (`map` and `reduce`).
*   **The Purist Constraint:** Callbacks must be stateless, pure functions (no database queries, no side effects) so the database can safely rerun them if hardware fails.
*   **Aggregation Pipelines:** To simplify MapReduce, modern NoSQL DBs offer declarative aggregation frameworks—essentially acting as SQL disguised as JSON.

---

## Graph-Like Data Models

Ideal for highly interconnected data where many-to-many patterns dominate. Graphs consist of **vertices** (nodes/entities) and **edges** (relationships) and offer excellent evolvability for adding new data types.

**1. Property Graph Model (e.g., Neo4j)**
*   **Vertices:** Have a unique ID, incoming/outgoing edges, and properties.
*   **Edges:** Have a unique ID, start/end vertices, a label, and properties.
*   *Note:* Relational databases can model this, but traversing arbitrary depths requires verbose, complex recursive SQL (`WITH RECURSIVE`), whereas graph languages handle it concisely.

**2. Cypher Query Language**
*   Declarative graph language using visual arrow syntax: `(tail) -[:LABEL]-> (head)`.
*   Supports recursive variable-length edge traversal.

**3. Triple-Stores & SPARQL**
*   **Triple-Store:** Stores facts as `(subject, predicate, object)`.
*   **Turtle Format:** Terse syntax using semicolons to group predicates under one subject.
*   **Semantic Web & RDF:** Uses URIs to prevent internet-wide naming collisions across combined datasets.
*   **SPARQL:** Declarative query language for RDF triple-stores. Predates Cypher with similar pattern-matching.

**4. Datalog**
*   Declarative logic programming (the foundation of Datomic).
*   Facts are formatted as `predicate(subject, object)`.
*   Queries use step-by-step logic rules (`:-`) that can be nested and safely reused across queries.

---

## System Building Takeaways

1.  **Match the Workload:** Use **Document** for tree-structured/read-together data; **Relational** for standardized many-to-one/transactional data; **Graph** for highly interconnected data.
2.  **Limit Document Nesting:** Deep nesting makes targeted queries difficult and requires brittle path indexes.
3.  **Keep Documents Small:** Because updates rewrite the whole file, large documents cause massive disk I/O penalties on minor writes.
4.  **Write Pure Functions for MapReduce:** Keep callbacks deterministic and stateless. Side-effects break automatic node crash recovery.
5.  **Index Access Paths:** When running recursive queries in relational databases, index both tail and head foreign keys to prevent sequential scans.
