"""Original fixed assessment questions. Change BANK_VERSION when editing them."""
import copy
import secrets
from ..db import uid

BANK_VERSION = 'skill-assessment-30-v3'
TECHNOLOGIES = ['Python', 'JavaScript', 'React', 'Django', 'SQL', 'Java']
ASSESSMENT_SKILL_GROUPS = {
    'Programming languages': ['Python', 'JavaScript', 'TypeScript', 'Java', 'C++', 'C#', 'Go', 'PHP', 'Ruby', 'Rust', 'Kotlin', 'Swift'],
    'Frontend development': ['HTML', 'CSS', 'React', 'Angular', 'Vue', 'Svelte', 'Next.js'],
    'Backend development': ['Django', 'Flask', 'FastAPI', 'Node.js', 'Express', 'Spring Boot', '.NET', 'Laravel', 'ASP.NET', 'REST APIs', 'GraphQL'],
    'Testing': ['pytest', 'Jest', 'Vitest', 'Playwright', 'Cypress', 'Selenium', 'JUnit'],
    'SQL and data': ['SQL', 'PostgreSQL', 'MySQL', 'SQLite', 'MongoDB', 'Redis'],
}
ASSESSMENT_SKILLS = list(dict.fromkeys(skill for group in ASSESSMENT_SKILL_GROUPS.values() for skill in group))
ASSESSMENT_QUESTION_COUNT = 30
# Correct answer is first here; every delivered attempt shuffles choices server-side.
ROWS = {
'Python': [
('Which Python collection is mutable?', 'list|tuple|str|frozenset', 'A list can be modified after creation; the other listed types are immutable.'),
('What does len({1, 1, 2}) return?', '2|3|1|0', 'Sets contain unique values, so this set contains 1 and 2.'),
('What does a Python generator return when called?', 'A generator iterator|A complete list|A string|A new thread', 'Calling a generator function creates an iterator. Its body advances when iterated.'),
('Which syntax catches a ValueError?', 'except ValueError:|catch ValueError:|handle ValueError:|error ValueError:', 'Python handles exceptions with try and except clauses.'),
('What does [x * 2 for x in range(3)] produce?', '[0, 2, 4]|[2, 4, 6]|[0, 1, 2]|[0, 2, 4, 6]', 'range(3) produces 0, 1, 2 and each value is multiplied by 2.'),
('Why is a mutable default function argument risky?', 'It is reused across calls|It is always copied|It makes the function recursive|It disables exceptions', 'Default argument expressions are evaluated at function definition time.'),
('What is the average lookup complexity of a Python dictionary?', 'O(1)|O(n)|O(n log n)|O(n squared)', 'Hash table lookup is average constant time, although collisions can worsen it.'),
('What does the with statement help manage?', 'Resource cleanup|Integer overflow|Package installation|Static typing', 'Context managers perform enter and exit actions, such as closing a file.'),
('Which operator tests object identity?', 'is|==|in|!=', 'is compares identity; == compares values using equality semantics.'),
('What does a decorator typically do?', 'Wrap or transform a function or class|Delete a module|Always start a thread|Convert every value to text', 'A decorator receives an object and returns the replacement bound to its name.'),
('What does dict.get("key", default) return when the key is missing?', 'The supplied default|Always raise KeyError|An empty dictionary|The key itself', 'dict.get returns its default value when the key is absent.'),
('What does enumerate(items) provide during iteration?', 'An index and each item|Only item indexes|A sorted copy|A reverse iterator', 'enumerate yields pairs containing a count and the corresponding item.'),
('Why use yield in a function?', 'To produce values lazily from a generator|To return every value at once|To create a new process|To catch an exception', 'yield suspends a generator and resumes it when the next value is requested.'),
('What does *args collect in a function definition?', 'Extra positional arguments as a tuple|Extra keyword arguments as a dictionary|All local variables|Only required arguments', '*args collects additional positional arguments into a tuple.'),
('What does **kwargs collect in a function definition?', 'Extra keyword arguments as a dictionary|Extra positional arguments as a list|The function return value|Imported module names', '**kwargs collects additional keyword arguments into a dictionary.'),
('What is the main purpose of a __name__ == "__main__" check?', 'Run entry-point code only when the file is executed directly|Prevent the module from being imported|Declare a private class|Enable type checking', 'When imported, a module name is its import path; direct execution sets it to __main__.'),
('What does the finally block do in exception handling?', 'Runs whether or not an exception occurred|Runs only when no exception occurs|Catches every exception automatically|Retries the try block', 'finally is intended for cleanup that must happen on either success or failure.'),
('What does `in` check when used with a dictionary?', 'Whether the key exists|Whether the value exists|Whether the dictionary is empty|Whether keys are sorted', 'Membership testing on a dictionary checks its keys.'),
('What does a Python context manager implement?', 'Setup and cleanup around a with block|Automatic retry of failed code|Parallel execution|Static type conversion', 'Context managers define entry and exit behavior, commonly for resource management.'),
('Which built-in is best for sorting without changing the original list?', 'sorted(items)|items.sort()|reversed(items)|list(items)', 'sorted returns a new sorted list, while list.sort mutates the list.'),
('What does the key argument to sorted() specify?', 'A function that supplies each item\'s sort key|The output list type|A comparison operator|The maximum number of items', 'The key function maps each item to a value used for ordering.'),
('What does `value = mapping.setdefault(key, default)` do when key is absent?', 'Inserts the default and returns it|Raises KeyError|Deletes the mapping|Returns None without changing the mapping', 'setdefault inserts the provided default when the key is missing and returns the stored value.'),
('Why might a dataclass be useful for a record-like class?', 'It generates common methods such as __init__|It makes every field immutable|It serializes fields to JSON automatically|It replaces inheritance', 'dataclasses can generate boilerplate methods from annotated fields.'),
('What does `async def` define?', 'A coroutine function|A new operating-system thread|A generator that cannot return|A synchronous callback', 'Calling an async function creates a coroutine that can be awaited.'),
('What is required to use `await` in ordinary Python code?', 'An async function or another supported async context|A class declaration|A generator expression|A context manager', 'await is used within async functions to suspend until an awaitable completes.'),
('Why use a set for repeated membership checks?', 'It provides average constant-time membership lookup|It preserves duplicate values|It sorts values automatically|It supports integer indexes', 'Sets use hashing and provide average O(1) membership checks.'),
('What does `pathlib.Path` provide?', 'An object-oriented interface for filesystem paths|A database connection pool|A URL router|A regular-expression compiler', 'Path objects provide methods for constructing and working with filesystem paths.'),
('What is a pytest fixture designed to provide?', 'Reusable setup or resources for tests|A production request handler|A replacement for assertions|A package installer', 'Fixtures supply test dependencies and can manage setup and teardown.'),
('What does `bytes.decode("utf-8")` do?', 'Converts bytes to text using UTF-8|Converts text to bytes|Compresses a string|Validates a Python identifier', 'decode interprets byte data according to the selected character encoding.'),
],
'JavaScript': [
('What does strict equality (===) avoid?', 'Implicit type coercion|All object comparisons|Boolean results|Checking primitive values', 'Strict equality compares values without converting between different types.'),
('Which keyword declares a block-scoped reassignable binding?', 'let|var|static|def', 'let is block-scoped and permits reassignment; const does not permit rebinding.'),
('What does an async function always return?', 'A Promise|A plain string|An array|An event listener', 'An async function wraps its return value in a Promise.'),
('What is a closure?', 'A function retaining access to its lexical environment|A closed browser tab|A class without methods|An expired Promise', 'Closures allow functions to access bindings from the scope where they were created.'),
('Which array method returns a new array of transformed elements?', 'map|forEach|push|pop', 'map applies a callback and collects its return values in a new array.'),
('What does JSON.parse do?', 'Converts JSON text into a JavaScript value|Runs JavaScript source|Encrypts an object|Sends an HTTP request', 'JSON.parse parses JSON, not arbitrary JavaScript code.'),
('When is a Promise then callback normally run?', 'As a microtask after the current synchronous stack|Before the current expression completes|Only after one minute|On its own operating-system thread', 'Promise reactions run in the microtask queue after synchronous work yields.'),
('Which syntax creates a shallow copy of an array a?', '[...a]|a.cloneDeep()|copy(a, deep)|a === []', 'Array spread copies the top-level sequence but nested objects remain shared.'),
('What does event.preventDefault() do?', 'Cancels a cancelable default browser action|Stops all network traffic|Always stops event propagation|Deletes the event target', 'Preventing the default action is separate from stopping event propagation.'),
('What should you check after fetch resolves for an HTTP 404?', 'response.ok or response.status|Whether fetch returned undefined|Whether a catch always ran|Whether JSON is encrypted', 'fetch usually resolves for HTTP errors, so inspect the HTTP status yourself.'),
],
'React': [
('What should a React component return?', 'A renderable React node|A SQL connection|Only a string|A CSS file path', 'Components describe renderable UI with React nodes, commonly JSX.'),
('Which hook stores local component state?', 'useState|useRoute|useStyle|useQuerySQL', 'useState gives a component a state value and a setter.'),
('Why do list items need stable keys?', 'To help React track item identity|To encrypt the list|To sort the array automatically|To avoid using props', 'Stable keys help reconciliation preserve the correct component identity.'),
('How should you update an array held in React state?', 'Create a new array and use its setter|Mutate it and skip the setter|Change the DOM directly|Assign to a prop', 'Treat state as immutable and pass a new reference to the setter.'),
('What is a controlled input?', 'An input whose value is driven by React state|An input that cannot be edited|An input outside the DOM|A server-only input', 'A controlled input receives its value and updates it through an event handler.'),
('Where may hooks normally be called?', 'At the top level of components or custom hooks|Inside any conditional branch|Only inside click handlers|Inside ordinary class methods', 'Stable hook call order is required; do not call hooks conditionally.'),
('What is an effect cleanup useful for?', 'Removing subscriptions or timers|Changing every prop|Skipping all renders|Writing JSX into CSS', 'Cleanup releases external resources and avoids obsolete subscriptions.'),
('How can state be shared between sibling components?', 'Lift it to a common parent|Copy it into global HTML|Mutate one sibling from the other|Use duplicate keys', 'A common owner can pass state and callbacks to both siblings.'),
('What does useRef preserve across renders?', 'A mutable reference that does not itself trigger rendering|An automatic HTTP response|A new component class each render|Only immutable numbers', 'The ref object persists and changing current does not trigger a render.'),
('Which update safely increments based on previous state?', 'setCount(c => c + 1)|count++|props.count = count + 1|setCount = count + 1', 'A functional state update receives the pending previous state.'),
],
'Django': [
('Which Django layer maps URL paths to view functions?', 'URLconf|Template loader|Password hasher|Migration recorder', 'URL patterns route a matching request path to its view.'),
('What does a Django migration describe?', 'A database schema change|A browser animation|A password value|A CSS dependency', 'Migrations track and apply changes to the database schema for ORM models.'),
('Why should you use Django password hashing helpers?', 'To store salted adaptive password hashes|To store plaintext passwords|To make passwords reversible|To place passwords in URLs', 'Adaptive salted hashes make offline password guessing more expensive.'),
('What is CSRF protection designed to prevent?', 'Unwanted authenticated cross-site requests|Every possible SQL query|All phishing email|Reading public pages', 'CSRF protections stop another site from silently triggering state changes using a user session.'),
('Which ORM method retrieves exactly one matching object?', 'get|filter|all|order_by', 'get expects one result and raises an exception if there are zero or multiple results.'),
('What does select_related primarily optimize?', 'Fetching related foreign-key or one-to-one objects|CSS delivery|Password hashing|Email formatting', 'select_related uses joins to avoid additional queries for suitable relations.'),
('Why validate data on the server?', 'Clients can bypass browser validation|Browsers never support forms|Validation is only for styling|It guarantees no network failures', 'Treat client requests as untrusted and validate on the server.'),
('What does Django template autoescaping reduce?', 'HTML injection and many XSS risks|Database storage size|All CSRF risks|Server CPU temperature', 'Autoescaping escapes HTML special characters; unsafe contexts still need care.'),
('What should DEBUG normally be in production?', 'False|True|The database password|An empty list', 'Production must not expose development tracebacks and sensitive configuration details.'),
('What is middleware used for?', 'Cross-cutting request and response processing|Only creating database indexes|Only rendering images|Changing Python syntax', 'Middleware can implement behavior such as security headers and request processing.'),
],
'SQL': [
('Which clause filters rows before grouping?', 'WHERE|HAVING|ORDER BY|LIMIT', 'WHERE filters input rows; HAVING filters grouped results.'),
('Which join preserves all rows from the left table?', 'LEFT JOIN|INNER JOIN|CROSS JOIN only|SELF JOIN only', 'LEFT JOIN keeps unmatched left rows and fills right-side columns with NULL.'),
('What does COUNT(*) count?', 'Rows including rows with NULL values|Only non-NULL values in one column|Only distinct rows|Only primary keys', 'COUNT(*) counts rows; COUNT(column) ignores NULL in that column.'),
('How do you correctly test whether a value is NULL?', 'IS NULL|= NULL|== NULL|LIKE NULL', 'NULL uses three-valued logic, so use IS NULL rather than ordinary equality.'),
('What does a primary key guarantee?', 'Unique non-NULL row identifiers|Rows are always sorted|Every column is numeric|No foreign keys are allowed', 'A primary key uniquely identifies a row and does not allow NULL.'),
('What can an index trade for faster reads?', 'Additional storage and write cost|Guaranteed zero storage|Removal of all locks|Automatic data encryption', 'Indexes consume space and must be maintained when indexed data changes.'),
('Which command commits a transaction?', 'COMMIT|SAVE|PERSIST ALL|FINISH TABLE', 'COMMIT makes a successful transaction durable according to database guarantees.'),
('How do parameterized queries help security?', 'Separate SQL structure from supplied values|Make all users administrators|Disable authentication|Automatically hide all data', 'Parameters prevent values being interpreted as SQL syntax.'),
('What does GROUP BY do?', 'Groups rows for aggregate calculations|Deletes duplicate tables|Sorts every column descending|Starts a transaction', 'GROUP BY combines rows with matching grouping keys for aggregates.'),
('Which query reliably returns the highest salary first?', 'SELECT salary FROM employees ORDER BY salary DESC|SELECT salary FROM employees|SELECT salary FROM employees LIMIT 1|SELECT salary FROM employees GROUP BY salary', 'Only an explicit appropriate ORDER BY guarantees the requested ordering.'),
],
'Java': [
('Which Java type represents a true/false value?', 'boolean|bool|bitstring|truth', 'Java uses the primitive boolean type for true and false.'),
('Which method is the usual Java application entry point?', 'public static void main(String[] args)|public run()|start application()|private void entry()', 'The conventional Java launcher invokes a public static main method with String[] arguments.'),
('How do you normally compare String contents?', 'equals()|==|===|compareIdentity()', 'equals compares String contents; == checks reference identity.'),
('What does an interface primarily define?', 'A contract for implementing types|An operating-system process|Only a database table|A memory address', 'Interfaces define capabilities that implementing classes provide.'),
('Which collection stores unique elements?', 'Set|List|ArrayList only|StringBuilder', 'Set does not contain duplicate elements according to its equality semantics.'),
('What does final on a variable prevent?', 'Reassigning the variable|All mutation of referenced objects|Reading the variable|Garbage collection', 'A final reference cannot be reassigned, but the referenced object may still be mutable.'),
('What is method overloading?', 'Methods with the same name and different parameter lists|Changing only a return type|Deleting inherited methods|Making all methods static', 'Overloaded methods differ in their parameter lists.'),
('What does try-with-resources manage?', 'Automatic closing of AutoCloseable resources|Automatic class inheritance|Starting all threads|Disabling exceptions', 'Resources implementing AutoCloseable are closed when the block exits.'),
('Why use a synchronized block?', 'To coordinate access using a shared monitor|To make every method faster|To bypass thread safety|To copy a class', 'Threads locking the same monitor can coordinate mutually exclusive access.'),
('Which map is designed for concurrent access?', 'ConcurrentHashMap|An unsynchronized HashMap always|TreeMap always|ArrayList', 'ConcurrentHashMap supports concurrent access; plain HashMap needs external coordination.'),
],
'MongoDB': [
('A query filters by tenantId and status, then sorts by createdAt. Which compound index best supports that shape?', '{tenantId: 1, status: 1, createdAt: -1}|{createdAt: -1, status: 1, tenantId: 1}|{status: 1, createdAt: -1}|{tenantId: 1, unrelatedField: 1}', 'Put equality fields before the sort field so the index can narrow the range and provide the requested ordering.'),
('An index is {status: 1, createdAt: -1, amount: 1}. Which query best follows the equality-sort-range guideline?', 'Match status, sort by createdAt descending, then range-filter amount|Range-filter amount, sort by createdAt, then match status|Sort by amount and range-filter status|Match createdAt by range and sort by status', 'Equality predicates precede sort keys, which precede range keys in the ESR guideline.'),
('An explain plan shows IXSCAN examining 900,000 keys for 1,200 returned documents. What is the most useful next step?', 'Use executionStats to inspect selectivity and test a compound index matching the filters and sort|Add the same single-field index again|Increase the query limit so fewer keys are examined|Replace the query with a collection scan without comparing plans', 'A high keys-examined-to-results ratio suggests poor selectivity or an index that does not match the query shape.'),
('When can a MongoDB query be covered by an index?', 'All queried and projected fields are in the index, and the plan avoids fetching documents|The collection has any index, even if queried fields are absent|The query returns fewer than ten documents|The query uses only an aggregation pipeline', 'A covered query can be answered from index keys without fetching full documents.'),
('A field has millions of distinct values, but a query matches almost every document. Why may its index provide little benefit?', 'The predicate has low selectivity, so scanning the index and fetching documents may cost more than a collection scan|High cardinality prevents MongoDB from building an index|Indexes only help fields with repeated values|The query planner cannot use indexes on large collections', 'Index usefulness depends on selectivity and query cost, not cardinality alone.'),
('You need a unique email constraint only for documents where email is present. Which index fits?', 'A unique partial index with a filter requiring email to exist|A non-unique text index on every field|A TTL index on email|A unique hashed index without a partial filter', 'A partial unique index enforces uniqueness only for documents matching its filter.'),
('A compound multikey index is being built over two fields that are both arrays in the same document. What is the key constraint?', 'A compound multikey index cannot index parallel arrays in one document|MongoDB silently indexes only the first array|Both arrays must contain the same values|The index becomes a text index automatically', 'A compound multikey index cannot index multiple array fields in the same document because the combinations can explode.'),
('A collection has unpredictable nested fields and needs selective indexing across them. What is a reasonable use for a wildcard index?', 'Index the relevant paths when the field set is not known in advance, while measuring its broader index cost|Replace every targeted index because wildcard indexes are always smaller|Use it to enforce uniqueness across all nested values|Use it only to sort by any field without scanning', 'Wildcard indexes support queries on unknown or changing field paths but can be larger and less efficient than targeted indexes.'),
('A TTL index is configured with expireAfterSeconds: 3600. What should the application assume?', 'Expired documents are removed asynchronously, not exactly at the one-hour boundary|Documents are deleted synchronously on every read|The index prevents documents older than one hour from being inserted|TTL applies only after a manual compact command', 'The TTL monitor performs background deletion, so expiration is not an exact real-time deadline.'),
('A query uses a case-insensitive collation, but an index was created with simple collation. What is the likely result?', 'The index may not support the query’s collation semantics|MongoDB automatically changes the index collation per query|The query is rejected because collations cannot be used with indexes|The index becomes case-insensitive after the first query', 'An operation generally needs a compatible collation to use an index for string comparisons.'),
('A large aggregation begins with $project, $unwind, and then $match. Which change is usually worth evaluating first?', 'Move a selective $match earlier when it preserves the intended semantics|Move $group to the first stage unconditionally|Replace $match with $sort|Remove all projection stages because they always block optimization', 'Filtering early can reduce documents processed by later stages, provided the reordered pipeline preserves semantics.'),
('A $lookup joins orders.customerId to customers._id and is slow on a large customers collection. What is the most direct index check?', 'Confirm customers._id is indexed and inspect the lookup plan and cardinalities|Add a TTL index to orders.customerId|Index only an unrelated field in customers|Increase allowDiskUse because it indexes the foreign collection', 'The foreign join field should be indexed for efficient equality lookups; _id is indexed by default, but plan and data shape still matter.'),
('An aggregation unwinds an optional array but must retain documents where the array is missing or empty. Which setting is appropriate?', '$unwind with preserveNullAndEmptyArrays: true|$unwind with includeArrayIndex only|$match with the array field excluded|$group with allowDiskUse: true', 'preserveNullAndEmptyArrays keeps documents with null, missing, or empty arrays in the output.'),
('A pipeline sorts a large result set and then keeps only the first 20 documents. What should you test?', 'Whether an index can provide the sort and whether an early limit can reduce work|Whether $sort can be replaced with $unwind|Whether to move $limit before a required filter regardless of semantics|Whether to add a TTL index to the sort field', 'An index-supported sort and a compatible limit can reduce sorting and materialization work.'),
('A $facet aggregation processes a very large input and exceeds its per-stage memory limit. Which statement is accurate?', 'The $facet stage has a 100 MB limit and cannot spill that stage to disk with allowDiskUse|Setting allowDiskUse always removes every aggregation limit|$facet automatically partitions results across shards|The limit applies only to the final BSON document size', '$facet has a stage-specific 100 MB limit that allowDiskUse does not remove; the final output document also has BSON size limits.'),
('An application needs a multi-document transaction. Which deployment requirement should be checked first?', 'Use a replica set or sharded cluster; standalone deployments do not support transactions|Enable a TTL index on each collection|Set readPreference to secondaryPreferred on every operation|Create a text index before starting the transaction', 'MongoDB multi-document transactions require a replica set or sharded cluster.'),
('A transaction must read a consistent snapshot across several documents. Which read concern is designed for snapshot semantics?', 'snapshot|available|local only|nearest', 'The snapshot read concern provides a synchronized point-in-time view for supported transaction contexts.'),
('Two fields in the same MongoDB document must change atomically. What is usually the simplest approach?', 'Update both fields in one single-document atomic write|Use two writes and rely on eventual consistency|Start a multi-document transaction for every update|Write each field to a separate collection', 'MongoDB guarantees atomicity at the single-document level, including updates to multiple fields.'),
('A client retries an update after a timeout and must avoid overwriting a concurrent change. Which pattern is most suitable?', 'Include the expected version in the update filter and increment it on success|Read the document once and issue an unconditional replacement later|Use a secondary read and ignore the update result|Add a TTL index to the version field', 'A compare-and-set filter on a version value detects concurrent modifications before applying the update.'),
('A change-stream consumer restarts after a brief outage. What should it persist to resume safely?', 'The resume token from the last successfully processed change|The collection count at startup|The current wall-clock time rounded to a minute|The latest ObjectId from any collection', 'Resume tokens identify a position in the change stream and should be checkpointed after processing.'),
('A bounded profile object is almost always read with its parent and updated atomically. Which data model is usually preferable?', 'Embed the profile in the parent document if it stays within BSON limits and duplication is acceptable|Reference it in another collection in every case|Store every field as a separate collection|Convert the profile into an index', 'Embedding can reduce read joins and preserve atomic single-document updates for bounded, co-read data.'),
('An event collection grows without bound, but recent events are read together in fixed-size windows. Which pattern can control document growth?', 'Bucket events into bounded documents and rotate buckets|Keep appending to one array forever|Create one collection per event|Store all events in a single large embedded array', 'The bucket pattern groups a bounded number or time span of events to avoid unbounded arrays and document growth.'),
('A paginated query uses skip(500000) and becomes slower as users move forward. What is a better strategy?', 'Use range pagination on a stable indexed sort key and the last-seen value|Increase skip in larger batches|Sort on an unindexed random field|Fetch the entire collection and discard earlier rows in the application', 'Range pagination can seek from an indexed cursor value instead of scanning and discarding a large offset.'),
('A ranged shard key sends most new writes to one shard because values increase monotonically. What is the main risk?', 'A write hotspot on the shard owning the newest key range|Every query becomes a scatter-gather query automatically|The balancer stops migrating all chunks permanently|MongoDB converts the collection to unsharded mode', 'Monotonically increasing shard keys can concentrate new inserts on the shard owning the upper range.'),
('A collection needs writes distributed across many shards, but most reads are exact-key lookups rather than ranges. Which shard-key option may help distribute writes?', 'A hashed shard key with sufficient value diversity|A monotonically increasing range key|A shard key with the same constant value for every document|No shard key on a sharded collection', 'Hashing spreads values more evenly, though it limits efficient range targeting.'),
('A sharded collection needs a unique index on {tenantId, email}. What must be true for MongoDB to enforce that uniqueness cluster-wide?', 'The unique index must include the shard key as a prefix|The index must be a text index|Every shard must use a different collation|The collection must have no shard key', 'For sharded collections, unique indexes generally need the shard key as a prefix to enforce uniqueness across shards.'),
('A sharded cluster assigns a tenant range to a particular set of shards. Which feature is designed for this placement policy?', 'Zone sharding with zone ranges and shard tags|A TTL index with a long expiration|A local read concern|A wildcard index on tenantId', 'Zones associate shard-key ranges with tagged shards to control data placement.'),
('An application stores currency as a binary floating-point double and observes rounding artifacts. Which BSON type is designed for decimal arithmetic?', 'Decimal128|ObjectId|BinData|Timestamp', 'Decimal128 represents decimal values with base-10 precision suitable for many monetary calculations.'),
('An update should modify only array elements whose status is "queued" without replacing the whole array. Which feature is appropriate?', 'Filtered positional updates with arrayFilters|$push with $each only|A TTL index on the array|A replacement update that omits the array', 'arrayFilters let positional update operators target matching elements in an array.'),
('A primary steps down after acknowledging writes with w: 1, and a recently acknowledged write is absent after failover. Which setting better matches a requirement for replica-set majority acknowledgment?', 'Write concern w: "majority"|Read preference secondaryPreferred|Read concern available|Write concern w: 0', 'Majority write concern waits for acknowledgment from a majority of voting members, reducing rollback risk after failover.'),
],
}


def questions(technology, shuffle=True):
    result = []
    for i, (question, answers, explanation) in enumerate(ROWS[technology]):
        options = answers.split('|')
        correct_text = options[0]
        if shuffle:
            secrets.SystemRandom().shuffle(options)
        result.append({'id': uid(), 'question': question, 'options': options,
                       'correct': options.index(correct_text), 'explanation': explanation})
    if shuffle:
        secrets.SystemRandom().shuffle(result)
    return result


def interview_questions(technology, difficulty):
    base = [
        f'Explain a core concept in {technology} and show a small example of how you used it.',
        f'Describe how you would debug an unexpected result in a {technology} project.',
        f'How would you test a feature written with {technology}? Give specific test cases.',
        f'Describe a performance or security problem in {technology} and how you would approach it.',
        f'Walk me through a {technology} project decision, its trade-offs and what you learned.',
    ]
    if difficulty == 'medium':
        base[0] = f'Explain how you would structure a maintainable {technology} application and justify your choices.'
    if difficulty == 'hard':
        base[0] = f'How would you diagnose a concurrency or scalability failure in a production {technology} application?'
        base[3] = f'Compare two architecture choices for a high-load {technology} service, including failure modes and observability.'
    return base


FALLBACK_SCENARIOS = [
    ('invalid input', 'Validate data at the boundary and return a clear error.'),
    ('unexpected errors', 'Handle expected failures explicitly and preserve enough context to debug them.'),
    ('an intermittent bug', 'Reproduce it, inspect evidence, isolate the change, and add a regression test.'),
    ('a slow operation', 'Measure a representative workload before choosing an optimization.'),
    ('a security-sensitive value', 'Keep secrets out of source control and restrict access to what is needed.'),
    ('a dependency update', 'Review the change, run the relevant test suite, and deploy it in a controlled way.'),
    ('a boundary condition', 'Add a focused test for the edge case and define the expected behavior.'),
    ('a production failure', 'Limit impact first, then investigate logs and metrics before changing the system.'),
    ('repeated logic', 'Extract a small reusable unit while preserving clear responsibilities.'),
    ('a data update that can partially fail', 'Use a transaction or an explicit recovery strategy to keep state consistent.'),
    ('a performance regression', 'Compare measurements before and after the change on the same workload.'),
    ('a public interface change', 'Preserve compatibility or version the change and communicate its impact.'),
    ('an access-control check', 'Enforce authorization at the trusted boundary, not only in the user interface.'),
    ('a flaky test', 'Identify shared state or timing assumptions and make the test deterministic.'),
    ('a resource that must be released', 'Use the language or framework resource-lifecycle mechanism and test cleanup.'),
    ('concurrent updates', 'Define the consistency requirement and use synchronization or atomic operations where needed.'),
    ('a deployment configuration', 'Validate configuration at startup and fail clearly when required values are missing.'),
    ('an external service timeout', 'Set a bounded timeout and provide a safe retry or fallback policy.'),
    ('a complex change request', 'Break it into verifiable steps and test behavior at each important boundary.'),
    ('a code review disagreement', 'Compare the alternatives against requirements, maintainability, and measurable risks.'),
    ('a data migration', 'Back up or stage the change, validate the result, and define a rollback path.'),
    ('a user-facing validation message', 'Explain what needs correction and associate the message with the relevant input.'),
    ('an accessibility issue', 'Use semantic controls and verify the experience with keyboard and assistive technology.'),
    ('a growing dataset', 'Choose an access pattern and data structure that match measured query needs.'),
    ('a repeated network request', 'Avoid unnecessary calls and handle loading, failure, and stale responses explicitly.'),
    ('a change with uncertain impact', 'Add observability and release it incrementally so regressions are detectable.'),
    ('an incomplete requirement', 'Clarify expected behavior and record assumptions before implementing the change.'),
    ('an unsafe output value', 'Encode or parameterize it for the destination context rather than concatenating it blindly.'),
    ('a maintainability concern', 'Prefer the simplest design that meets the requirement and add a test for its contract.'),
    ('a bug report without clear steps', 'Collect a minimal reproduction and the relevant environment details before changing code.'),
]


def assessment_fallback_questions(skill):
    rows = list(ROWS.get(skill, []))
    for topic, practice in FALLBACK_SCENARIOS:
        if len(rows) >= ASSESSMENT_QUESTION_COUNT:
            break
        question = f'When using {skill}, what is a sound approach to {topic}?'
        correct = practice
        wrong = [
            'Skip verification and assume the normal case will always occur.',
            'Suppress the issue so it cannot be observed by users or maintainers.',
            'Make a broad change without testing the affected behavior.',
        ]
        options = [correct, *wrong]
        secrets.SystemRandom().shuffle(options)
        rows.append((question, '|'.join(options), f'This is a reliable general engineering practice when working with {skill}: {practice}'))
    result = []
    for index, (question, answer_text, explanation) in enumerate(rows[:ASSESSMENT_QUESTION_COUNT]):
        options = answer_text.split('|')
        correct_text = options[0]
        secrets.SystemRandom().shuffle(options)
        result.append({'id': uid(), 'question': question, 'options': options,
                       'correct': options.index(correct_text), 'explanation': explanation})
    return result
