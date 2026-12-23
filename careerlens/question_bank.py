"""Hand-written material for interview practice. Plain data: no Streamlit, network or AI."""
from typing import NamedTuple

LEVELS = ("Beginner", "Intermediate", "Advanced")
CATEGORIES = ("Technical concepts", "Implementation explanation", "Design decisions", "Debugging", "Optimization")


class Topic(NamedTuple):
    ideas: tuple  # what a good explanation of the concept covers
    alternative: str  # something to compare the design with
    bug: str  # completes "Suppose ..."
    checks: tuple  # how to approach that bug
    cost: str  # a common performance concern
    fixes: tuple


def _topic(ideas, alternative, bug, checks, cost, fixes):
    return Topic(tuple(ideas), alternative, bug, tuple(checks), cost, tuple(fixes))


TOPICS = {
    "pandas": _topic(
        ["DataFrame and Series, labelled axes and column dtypes", "Vectorised operations instead of row loops",
         "Index alignment, and when a result is a copy"], "plain Python, the csv module or SQL",
        "a column arrives with the wrong dtype or unexpected missing values",
        ["Inspect dtypes, a few rows and null counts", "Validate columns and types where data enters"],
        "row-by-row work and unneeded columns held in memory",
        ["Prefer vectorised operations to apply or iterrows", "Load only needed columns, or read in chunks"]),
    "numpy": _topic(
        ["Array shape, dtype and contiguous memory", "Broadcasting rules", "Views versus copies when slicing"],
        "Python lists or pandas", "an array has an unexpected shape, or values broadcast without an error",
        ["Print shapes and dtypes before and after the step", "Assert the shapes the code expects"],
        "Python loops over elements and large temporary arrays",
        ["Use array operations", "Choose a smaller dtype where precision allows"]),
    "matplotlib": _topic(
        ["Figure, Axes and the objects drawn on them", "pyplot's global state versus the object interface",
         "Saving a figure versus showing it"], "Plotly or a plain table",
        "a chart is blank, overlapping, or drawn on top of an earlier one",
        ["Check which figure and axes receive each call", "Plot a tiny known dataset"],
        "creating many figures without closing them",
        ["Close figures after use", "Downsample before plotting very large series"]),
    "plotly": _topic(
        ["Figure, traces and layout", "Interaction happens in the browser", "Matching the chart type to the question"],
        "Matplotlib or a plain table", "points or labels are missing, out of order or treated as the wrong type",
        ["Inspect the data passed to each trace", "Check column types and sort order"],
        "sending very large datasets to the browser",
        ["Aggregate or sample before plotting", "Use a WebGL trace for many points"]),
    "streamlit": _topic(
        ["When a widget triggers a full script rerun and when only a fragment reruns", "Widgets, keys and session state",
         "Caching with cache_data and cache_resource"], "a Flask or FastAPI service with its own front end",
        "a value resets, or stale output stays after an interaction",
        ["Trace which reruns happen and what each widget key holds", "Check what is cached and by which arguments"],
        "expensive work repeating on every rerun",
        ["Cache pure data loading", "Group inputs in a form, or rerun only a fragment"]),
    "flask": _topic(
        ["Routes, the request context and responses", "The application object and blueprints",
         "The development server versus a production WSGI server"], "FastAPI or Django",
        "a route returns 404, 405 or 500 for some requests",
        ["Check the URL rule, methods and logs", "Reproduce with the test client"],
        "slow work inside a request keeping a worker busy",
        ["Move long tasks to a background queue", "Cache or paginate large responses"]),
    "fastapi": _topic(
        ["Path operations and validation from type hints", "Dependency injection", "async def versus def endpoints"],
        "Flask or Django", "a reasonable request is rejected with 422, or the server stops responding",
        ["Read the validation error body", "Look for blocking calls inside async endpoints"],
        "blocking calls inside async endpoints",
        ["Use async clients, or declare the endpoint with def", "Reuse connections across requests"]),
    "django": _topic(
        ["Models, views, URLs and templates", "Querysets are lazy", "Migrations"], "Flask or FastAPI with an ORM",
        "a page shows wrong data, or a migration fails on existing rows",
        ["Inspect the SQL a queryset produces", "Test the migration on a copy of realistic data"],
        "one query per related object (N+1)",
        ["Use select_related or prefetch_related", "Add indexes for filtered columns"]),
    "sklearn": _topic(
        ["Estimators with fit, predict and transform", "Training, validation and test data",
         "Choosing a metric that suits the problem"], "a simple rule-based baseline or a deep learning library",
        "a model scores well in development and badly on new data",
        ["Look for data leakage and overfitting", "Compare against a baseline on held-out data"],
        "repeating preprocessing across a large parameter search",
        ["Use a Pipeline and cache its steps", "Narrow the search, then run it in parallel"]),
    "tensorflow": _topic(
        ["Tensors, layers and the training loop", "Eager execution and compiled graphs", "Loss, optimiser and metrics"],
        "PyTorch or scikit-learn", "the loss becomes NaN or stops improving",
        ["Check inputs, labels and learning rate", "Overfit one small batch first"],
        "an input pipeline that leaves the model waiting",
        ["Batch and prefetch with tf.data", "Profile before changing the model"]),
    "pytorch": _topic(
        ["Tensors and automatic differentiation", "Modules, forward and the training loop",
         "train() and eval() mode, and no_grad()"], "TensorFlow or scikit-learn",
        "the loss does not fall, or evaluation differs between runs",
        ["Check gradients are cleared and applied", "Fix seeds and confirm eval mode"],
        "moving data between CPU and GPU more than needed",
        ["Keep tensors on one device", "Tune data loading and batch size"]),
    "gemini": _topic(
        ["Prompts, responses and model choice", "Token limits and cost", "Model output is untrusted input"],
        "fixed rules or another model provider", "a call fails, times out, or replies in an unexpected format",
        ["Handle errors and validate the response shape", "Keep keys out of code and logs"],
        "latency and cost of repeated or oversized requests",
        ["Send only what is needed", "Cache where the answer may safely be reused"]),
    "openai": _topic(
        ["Prompts, responses and model choice", "Token limits and cost", "Model output is untrusted input"],
        "fixed rules or another model provider", "a call fails, times out, or replies in an unexpected format",
        ["Handle errors and validate the response shape", "Keep keys out of code and logs"],
        "latency and cost of repeated or oversized requests",
        ["Send only what is needed", "Cache where the answer may safely be reused"]),
    "pydantic": _topic(
        ["Models built from type hints", "Coercion versus strict validation", "Serialising a model"],
        "dataclasses with manual checks", "input is silently converted, or rejected with a confusing error",
        ["Read the structured validation errors", "Decide where strict mode is needed"],
        "validating the same large or nested data repeatedly",
        ["Validate once at the boundary", "Keep models close to the data actually used"]),
    "sqlite": _topic(
        ["A database held in one file", "Transactions and commit", "Parameterised queries"],
        "a server database such as PostgreSQL, or plain files",
        "a 'database is locked' error appears, or saved changes never show",
        ["Check commits and how long transactions stay open", "A with block on a connection does not close it"],
        "full table scans and committing one row at a time",
        ["Add indexes and read the query plan", "Group writes in one transaction"]),
    "sqlalchemy": _topic(
        ["Engine, connection and session", "Flush versus commit", "Lazy versus eager loading"],
        "raw SQL or another ORM", "an object is stale or detached, or a change is not saved",
        ["Follow the session's lifetime", "Log the SQL that is emitted"],
        "one query per related row, and loading more rows than needed",
        ["Choose eager loading where rows are used", "Select only needed columns and paginate"]),
    "http": _topic(
        ["Methods, status codes and headers", "Timeouts and error handling", "Connection reuse with a session"],
        "an official SDK or an asynchronous client", "a request hangs, or fails only now and then",
        ["Set an explicit timeout and check the status code", "Retry only safe requests, with backoff"],
        "sending requests one at a time, or reconnecting for each",
        ["Reuse a session", "Run independent requests concurrently, within the service's limits"]),
    "unittest": _topic(
        ["TestCase, assertions, setUp and tearDown", "Keeping tests independent", "Mocking external services"],
        "pytest", "a test passes alone but fails in the full suite",
        ["Look for shared state and test order", "Reset patches and temporary files"],
        "slow tests that reach real services or disks",
        ["Replace external calls with fakes", "Share costly setup only when it is read-only"]),
    "pytest": _topic(
        ["Plain assert with detailed failure output", "Fixtures and their scopes", "Parametrised tests"],
        "unittest", "a test is flaky or depends on the order tests run in",
        ["Isolate fixtures and global state", "Control time, randomness and the network"],
        "expensive setup repeated for every test",
        ["Widen a fixture's scope only when safe", "Run independent tests in parallel"]),
    "pymupdf": _topic(
        ["Documents, pages and text extraction", "Reading order is not guaranteed in a PDF",
         "Scanned pages have no text layer"], "another PDF library, or OCR",
        "extracted text is empty or in the wrong order",
        ["Inspect the page's blocks", "Detect scanned or encrypted files and say so"],
        "holding large documents and all their text in memory",
        ["Process page by page", "Close documents and set size limits"]),
}

# Python itself is asked about through the construct that was found, not the language as a whole.
PYTHON_TOPICS = {
    "PY.FUNC": _topic(
        ["Parameters, return values and scope", "Why mutable default arguments surprise people",
         "One clear job per function"], "inline code or a class",
        "a function returns an unexpected value for some inputs",
        ["Write down expected results for edge cases", "Test the function on its own"],
        "repeating the same computation on every call",
        ["Compute once and pass the result", "Memoise only pure functions"]),
    "PY.ASYNC": _topic(
        ["Coroutines and the event loop", "Concurrency versus parallelism", "Cancellation and timeouts"],
        "threads or ordinary synchronous code", "a coroutine never runs, or the event loop stalls",
        ["Look for a missing await", "Look for blocking calls inside coroutines"],
        "awaiting independent operations one after another",
        ["Run them together with gather or a task group", "Limit how many run at once"]),
    "PY.CLASS": _topic(
        ["Instances, attributes and methods", "Class attributes versus instance attributes", "Special methods"],
        "plain functions or a dataclass", "two objects unexpectedly share state",
        ["Look for mutable class attributes", "Check what __init__ assigns"],
        "creating many heavy objects", ["Create expensive resources once", "Consider __slots__ only after measuring"]),
    "PY.INHERIT": _topic(
        ["Method resolution order", "Overriding and super()", "When composition is safer"], "composition",
        "a different method runs from the one expected",
        ["Inspect the class's __mro__", "Check every override calls super() where needed"],
        "layers of overrides repeating work", ["Flatten the hierarchy", "Move shared work to one place"]),
    "PY.DECORATOR": _topic(
        ["A decorator wraps or registers a function", "What functools.wraps preserves", "Order of stacked decorators"],
        "calling the wrapping function explicitly", "a decorated function behaves differently from its body",
        ["Read what the decorator returns", "Test the function with and without it"],
        "extra work the wrapper adds to each call", ["Measure the wrapper's cost", "Cache only when inputs allow it"]),
    "PY.EXCEPT": _topic(
        ["try, except, else and finally", "Catching specific exceptions", "Re-raising with context"],
        "checking conditions before acting", "an error is swallowed and the failure shows up much later",
        ["Narrow the except clause", "Log with the traceback, or re-raise"],
        "using exceptions for very frequent, expected cases",
        ["Check cheaply first when failure is common", "Keep the try block small"]),
    "PY.CONTEXT": _topic(
        ["What __enter__ and __exit__ do", "Cleanup when an error is raised", "What this manager actually releases"],
        "try and finally", "a resource stays open, or a change is not saved",
        ["Confirm what the manager does on exit", "Check which work happens inside the block"],
        "opening the same resource repeatedly inside a loop",
        ["Open once around the loop", "Keep the block no longer than needed"]),
    "PY.TYPES": _topic(
        ["Annotations are not enforced when the code runs", "What a static type checker adds",
         "Optional and generic types"], "docstrings or runtime validation",
        "a value of the wrong type gets through despite the annotations",
        ["Run a type checker", "Validate external input explicitly"],
        "runtime validation where static checking would be enough",
        ["Validate at boundaries only", "Keep types precise inside"]),
    "PY.ASSERT": _topic(
        ["What assert does", "Assertions are removed when Python runs with -O", "Assertions versus input validation"],
        "raising explicit exceptions", "a safety check silently stops running",
        ["Check how Python is launched", "Replace checks of external input with exceptions"],
        "expensive conditions inside assertions", ["Keep assertions cheap", "Move heavy checks into tests"]),
    "PY.TEST": _topic(
        ["Arrange, act and assert", "Testing behaviour rather than implementation", "Edge cases and failures"],
        "manual checking", "a test passes although the feature is broken",
        ["Make the test fail on purpose once", "Assert on results, not on calls alone"],
        "slow setup repeated across tests", ["Use small inputs", "Replace external services with fakes"]),
}

OTHER_PYTHON = _topic(
    ["What the call receives and returns", "Its side effects", "The errors it can raise"],
    "a different function or a few lines of your own", "a call fails for some inputs",
    ["Read the traceback from the bottom", "Reproduce with the smallest failing input"],
    "calls repeated inside loops", ["Profile first", "Move unchanging work out of the loop"])

class Exercise(NamedTuple):
    prompts: tuple[str, str, str]  # Beginner, Intermediate, Advanced
    purpose: str
    hints: tuple[str, ...]


# Match the full traced call. Findings contain the operation and line, but no argument values.
CALL_EXERCISES = {
    ("gemini", "google.genai.Client()"): {
        "Technical concepts": Exercise((
            "At {where}, what does {call} give the app? When does the app send the prompt?",
            "At {where}, how do the inputs to {call} differ from the inputs to a model request?",
            "How would you prove that {call} at {where} can succeed even if the first model request fails?"
        ), "Creating a client and asking the model a question are separate steps.", (
            "Client() returns a configured client. A later call sends the prompt and receives the reply.",
            "Name one setting you can trace, such as a timeout. Keep any API key private.",
            "For example, point to the method that sends a practice answer for feedback.")),
        "Implementation explanation": Exercise((
            "At {where}, where does the app keep the result of {call}, and how does it use it next?",
            "Trace the client returned by {call} at {where} from setup through a request to cleanup.",
            "How would you test the lifetime of the client from {call} at {where} if a request raises an error?"
        ), "Following the client shows which code owns the connection and its cleanup.", (
            "Find the variable after 'as' in a with block, or the name assigned to the client.",
            "Follow that variable to the method that makes the request.",
            "Check how the client closes on success and on an exception.")),
        "Design decisions": Exercise((
            "Why might the app keep the API key for {call} at {where} outside the source file?",
            "How would you let a test replace {call} at {where} with a fake client?",
            "How would you choose the lifetime of the client from {call} at {where} in a multi-user app?"
        ), "Client ownership affects how the app handles credentials, tests and cleanup.", (
            "Describe where configuration comes from without sharing secret values.",
            "Use a fake client in a test so a sample prompt stays local.",
            "Explain how to keep credentials separate across users and close unused clients.")),
        "Debugging": Exercise((
            "Suppose no reply appears. How would you check whether {call} at {where} succeeded?",
            "Suppose the first request fails after {call} at {where}. How would you distinguish a key issue from a quota limit?",
            "Suppose failures occur intermittently after {call} at {where}. How would you isolate the failing step safely?"
        ), "The step that fails determines what to check next.", (
            "Check client setup and the first request separately.",
            "Inspect the error category. Check credential configuration for access errors and quota for rate limits.",
            "Record the failing step without logging the key, prompt or reply.")),
        "Optimization": Exercise((
            "If the app feels slow, how could you time {call} at {where} separately from the model request?",
            "How would you check whether repeated calls to {call} at {where} affect response time?",
            "How would you benchmark reuse of the client from {call} at {where} while keeping sessions isolated?"
        ), "Measuring setup and request time separately helps identify the actual delay.", (
            "Count client creations and model requests separately for one action.",
            "Measure both steps with the same sample input across several runs.",
            "Before reusing a client, check credential scope and how it will be closed.")),
    },
    ("streamlit", "streamlit.set_page_config()"): {
        "Technical concepts": Exercise((
            "At {where}, what can {call} change in the browser tab and on the page?",
            "At {where}, which settings does {call} supply? How would a centered layout differ from a wide one?",
            "At {where}, which settings does {call} leave unspecified? How would you verify their effective values?"
        ), "Page settings affect both the browser tab and the space available for content.", (
            "Check the arguments on the linked line. Look for page_title and page_icon in the browser tab.",
            "Compare layout='centered' and layout='wide' at the same window width.",
            "Check initial_sidebar_state separately from the width of the page content.")),
        "Implementation explanation": Exercise((
            "At {where}, pick one setting in {call}. Where would you see its effect?",
            "Trace a setting passed to {call} at {where} from its source to a visible change on the page.",
            "How would you test that {call} at {where} applies the intended settings on every relevant page?"
        ), "Tracing one setting connects a Python argument to an observable result.", (
            "Find a literal or follow the variable that supplies a value.",
            "Predict what will change in the tab, sidebar or content area.",
            "Vary that setting in a local copy while keeping the other inputs fixed.")),
        "Design decisions": Exercise((
            "For the page configured by {call} at {where}, when would extra width help?",
            "Which layout would you choose in {call} at {where} for a page with both prose and wide tables?",
            "How would you balance dense charts and readable text across screen sizes using {call} at {where}?"
        ), "The best layout depends on what readers need to see together.", (
            "Compare the space a table needs with a comfortable line length for prose.",
            "Check the effect of opening the sidebar.",
            "Test a narrow viewport as well as a desktop window.")),
        "Debugging": Exercise((
            "Suppose the browser tab has an unexpected title. What would you inspect in {call} at {where}?",
            "Suppose the page looks too narrow. How would you separate {call} at {where} from container styling?",
            "Suppose page width varies between sessions. How would you isolate the effect of {call} at {where}?"
        ), "A page setting and an inner container can affect different parts of the display.", (
            "Check the active page and the exact arguments passed to the call.",
            "Compare a minimal page with the same configuration to the full view.",
            "Hold the viewport and sidebar state constant while testing one difference.")),
        "Optimization": Exercise((
            "How could you check whether {call} at {where} leaves enough space for a table?",
            "How would you measure whether a different layout in {call} at {where} reduces horizontal scrolling?",
            "Design a layout comparison for {call} at {where} that reduces scrolling without hurting readability."
        ), "A layout improvement needs an observable outcome.", (
            "Use the same content at fixed viewport widths.",
            "Compare horizontal overflow, line lengths and the number of visible columns.",
            "Check both sidebar states and avoid inferring faster computation from a wider layout.")),
    },
    ("streamlit", "streamlit.markdown()"): {
        "Technical concepts": Exercise((
            "What does {call} display at {where}? How would you display a word in bold?",
            "At {where}, how does {call} treat Markdown formatting and raw HTML by default?",
            "At {where}, how would you explain the rendering and trust implications of the options passed to {call}?"
        ), "Markdown formatting and embedded HTML follow different rules.", (
            "Find the body passed to the call.",
            "Compare Markdown bold syntax with an HTML tag in a small example.",
            "HTML tags are escaped by default. Check whether unsafe_allow_html is enabled here.")),
        "Implementation explanation": Exercise((
            "Where does the text passed to {call} at {where} come from, and what appears on screen?",
            "Trace the input to {call} at {where}. How does unsafe_allow_html affect what the browser displays?",
            "Trace the input to {call} at {where} across its transformations. Which assumptions would you test?"
        ), "The source of the text and the rendering options determine what users see.", (
            "Follow the body argument back to its literal, variable or function.",
            "Check unsafe_allow_html. Its default is False, so HTML tags appear as text.",
            "Compare the expected output with the page. Distinguish trusted templates from user input.")),
        "Design decisions": Exercise((
            "When would you use {call} at {where} instead of plain text?",
            "At {where}, compare {call} with st.text() for this input. Which formatting should survive?",
            "How would you separate trusted formatting from dynamic text around {call} at {where}?"
        ), "The choice of renderer affects readability and how external text is handled.", (
            "Identify which headings, links or emphasis are intentional.",
            "Use plain text when formatting should stay literal.",
            "Keep untrusted input separate from any HTML-enabled template.")),
        "Debugging": Exercise((
            "Suppose formatting looks wrong in {call} at {where}. What would you inspect first?",
            "Suppose HTML tags appear as text in {call} at {where}. How would you check whether that is expected?",
            "Suppose only some inputs render incorrectly in {call} at {where}. How would you isolate the cause?"
        ), "Unexpected formatting can come from the input string or the renderer.", (
            "Reproduce the issue with a short, non-sensitive string.",
            "Compare indentation, line breaks and Markdown syntax.",
            "Check unsafe_allow_html before changing anything. Keep untrusted HTML escaped.")),
        "Optimization": Exercise((
            "How would you check whether the text shown by {call} at {where} is unnecessarily long?",
            "If this page felt slow, how would you separate building the text from displaying it with {call} at {where}?",
            "How would you test a faster way to render long input with {call} at {where} while preserving formatting?"
        ), "Constructing a string and drawing its contents are separate costs.", (
            "Measure string construction separately from browser rendering.",
            "Compare short and long samples while keeping the rest of the page fixed.",
            "Verify the same headings, links and escaping after any change.")),
    },
}


# One extra pointer for operations common enough to deserve it, keyed by technology and final name.
OPERATION_POINTS = {
    ("pandas", "read_csv"): "Delimiter, encoding, dtypes, missing values and file size",
    ("pandas", "merge"): "Join type, key uniqueness and unexpected row counts",
    ("pandas", "concat"): "Axis, index duplication and column alignment",
    ("streamlit", "fragment"): "Which widgets rerun only this fragment and how it shares state with the rest of the app",
    ("streamlit", "cache_data"): "What makes a cache key, and when entries expire",
    ("sqlite", "connect"): "Where the file lives, and who closes the connection",
    ("sqlite", "execute"): "Placeholders instead of string formatting, to prevent SQL injection",
    ("flask", "route"): "Allowed methods, input validation and the response status",
    ("http", "get"): "Check this HTTP client's default timeout and how to override it for this request",
    ("http", "post"): "Whether repeating the request is safe",
    ("sklearn", "fit"): "Fit preprocessing on training data only",
    ("gemini", "generate_content"): "Validate the reply before using it",
    ("pydantic", "BaseModel"): "Which fields are required and what gets coerced",
    ("pytest", "raises"): "Match the specific exception and, if useful, its message",
    ("pytest", "fixture"): "Scope and teardown",
}

PYTHON_PHRASES = {
    "PY.FUNC": "defines a function", "PY.ASYNC": "defines an async function", "PY.CLASS": "defines a class",
    "PY.INHERIT": "uses class inheritance", "PY.DECORATOR": "uses a decorator", "PY.EXCEPT": "handles exceptions",
    "PY.CONTEXT": "uses a context manager", "PY.TYPES": "uses type annotations",
    "PY.ASSERT": "uses an assert statement", "PY.TEST": "contains a test function",
}

# {does}: what the line does. {where}: file and line. {name}: the technology.
TEMPLATES = {
    "Technical concepts": (
        "The code at {where} {does}. In plain words, what does this do, and what goes in and comes out?",
        "The code at {where} {does}. How does it work, and which default behaviour matters most here?",
        "The code at {where} {does}. Explain what happens underneath, and which edge cases would change its behaviour."),
    "Implementation explanation": (
        "Walk through {where}. What happens just before this step, and what uses its result?",
        "Trace the data and control flow around {where}. What does it depend on, and what does it assume?",
        "Review the code around {where} as if before a release. Which assumptions are unchecked, and how would you "
        "restructure and test it?"),
    "Design decisions": (
        "Why might {name} be used at {where}, and what would the code need without it?",
        "Compare {name} with {alternative} for the job done at {where}. When would you choose each?",
        "Suppose the load on {where} grew a hundredfold. Which decisions about {name} would you revisit, and why?"),
    "Debugging": (
        "Suppose the code at {where} raises an error or gives an odd result. What would you check first?",
        "Suppose {bug} around {where}. How would you reproduce it and narrow down the cause?",
        "Suppose {bug} around {where}, only in production and only sometimes. How would you investigate, and stop "
        "it coming back?"),
    "Optimization": (
        "What could make the code around {where} slow or wasteful? Suggest one improvement.",
        "A common cost with this kind of code is {cost}. How would you measure whether it matters at {where}?",
        "Design an improvement at {where} for {cost}. What does it trade away, and how would you prove the results "
        "are unchanged?"),
}

LEVEL_POINTS = (
    "Use plain language and one small example",
    "Point to the line and say how you would check your claim",
    "State your assumptions and the trade-offs",
)

PURPOSES = {
    "Technical concepts": "check the idea behind the code",
    "Implementation explanation": "explain how the code works",
    "Design decisions": "discuss why it is built this way",
    "Debugging": "reason about how it could fail",
    "Optimization": "reason about cost and trade-offs",
}
