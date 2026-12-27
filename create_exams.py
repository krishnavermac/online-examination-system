"""Repeatable sample data, with no default credentials."""

from models import db, Exam, Question

CATALOG = [
    (
        "Data Structures",
        20,
        "Test your knowledge of arrays, trees, stacks and graph traversal.",
        [
            (
                "Which data structure is typically used to implement breadth-first search?",
                "Stack",
                "Queue",
                "Heap",
                "Binary search tree",
                "B",
            ),
            (
                "Which traversal visits a binary search tree in sorted order?",
                "Preorder",
                "Postorder",
                "Inorder",
                "Level order",
                "C",
            ),
            (
                "Which operation removes the top element of a stack?",
                "push",
                "peek",
                "front",
                "pop",
                "D",
            ),
            (
                "What is the worst-case time for indexing an array?",
                "O(1)",
                "O(log n)",
                "O(n)",
                "O(n²)",
                "A",
            ),
            (
                "How many edges does a tree with 10 nodes have?",
                "8",
                "9",
                "10",
                "11",
                "B",
            ),
            (
                "Which structure supports efficient prefix lookups?",
                "Heap",
                "Stack",
                "Trie",
                "Queue",
                "C",
            ),
        ],
    ),
    (
        "Database Systems",
        15,
        "Explore relational models, SQL queries, keys and transactions.",
        [
            (
                "Which clause filters groups after aggregation?",
                "WHERE",
                "ORDER BY",
                "HAVING",
                "LIMIT",
                "C",
            ),
            (
                "Which keyword removes duplicate rows from query results?",
                "DISTINCT",
                "MERGE",
                "ALL",
                "INDEX",
                "A",
            ),
            (
                "Which ACID property means all or nothing?",
                "Isolation",
                "Consistency",
                "Durability",
                "Atomicity",
                "D",
            ),
            (
                "Which function counts every row in a table?",
                "COUNT(column)",
                "COUNT(*)",
                "SUM(*)",
                "SIZE(*)",
                "B",
            ),
            (
                "Which join keeps all records from the left table?",
                "INNER JOIN",
                "CROSS JOIN",
                "LEFT JOIN",
                "RIGHT JOIN",
                "C",
            ),
        ],
    ),
    (
        "Computer Networks",
        25,
        "Review the TCP/IP stack, routing and common network protocols.",
        [
            (
                "Which protocol provides reliable, ordered byte streams?",
                "UDP",
                "TCP",
                "ARP",
                "ICMP",
                "B",
            ),
            ("How many bits are in an IPv4 address?", "16", "32", "64", "128", "B"),
            (
                "Which service resolves domain names to IP addresses?",
                "FTP",
                "SMTP",
                "DNS",
                "NTP",
                "C",
            ),
            (
                "Which device forwards packets between IP networks?",
                "Router",
                "Hub",
                "Repeater",
                "Modem only",
                "A",
            ),
            (
                "Which protocol assigns addresses dynamically?",
                "SSH",
                "SMTP",
                "HTTPS",
                "DHCP",
                "D",
            ),
        ],
    ),
    (
        "Operating Systems",
        20,
        "Practice process scheduling, memory management and synchronization.",
        [
            (
                "Which scheduler uses a fixed time quantum?",
                "FCFS",
                "Round robin",
                "Non-preemptive SJF",
                "FIFO",
                "B",
            ),
            (
                "What is a fixed-sized unit of virtual memory called?",
                "Thread",
                "Frame",
                "Page",
                "Sector",
                "C",
            ),
            (
                "Which primitive can protect a critical section?",
                "Mutex",
                "Page table",
                "Timer tick",
                "Pipe buffer",
                "A",
            ),
            (
                "Which can contribute to deadlock?",
                "Preemption of all resources",
                "No shared resources",
                "No waiting",
                "Circular wait",
                "D",
            ),
            (
                "What does a context switch save and restore?",
                "File names",
                "CPU state",
                "Disk partitions",
                "Program source",
                "B",
            ),
        ],
    ),
    (
        "Python Essentials",
        15,
        "Check your understanding of collections, functions and control flow.",
        [
            (
                "Which built-in sequence is immutable?",
                "List",
                "Tuple",
                "Dictionary",
                "Set",
                "B",
            ),
            ("What does len(range(2, 9, 2)) return?", "3", "4", "5", "6", "B"),
            (
                "Which keyword starts a function definition?",
                "def",
                "fun",
                "function",
                "void",
                "A",
            ),
            ("What is the result of 7 // 2?", "3.5", "4", "3", "1", "C"),
            (
                "Which literal creates an empty dictionary?",
                "[]",
                "()",
                "set()",
                "{}",
                "D",
            ),
        ],
    ),
    (
        "Digital Electronics",
        30,
        "Apply Boolean logic to gates, flip-flops and combinational circuits.",
        [
            (
                "Which gate outputs 1 when exactly one of its two inputs is 1?",
                "AND",
                "OR",
                "XOR",
                "NOR",
                "C",
            ),
            (
                "How many select inputs does an 8-to-1 multiplexer need?",
                "2",
                "3",
                "4",
                "8",
                "B",
            ),
            ("Which gate is universal?", "AND", "OR", "XOR", "NAND", "D"),
            ("How many bits does one flip-flop store?", "1", "2", "4", "8", "A"),
            ("What is binary 1011 in decimal?", "9", "10", "11", "13", "C"),
        ],
    ),
]


def seed_exams():
    count = 0
    for title, duration, description, questions in CATALOG:
        if Exam.query.filter_by(title=title).first():
            continue
        exam = Exam(title=title, description=description, duration=duration)
        db.session.add(exam)
        db.session.flush()
        for text, a, b, c, d, key in questions:
            db.session.add(
                Question(
                    exam_id=exam.id,
                    question_text=text,
                    option_a=a,
                    option_b=b,
                    option_c=c,
                    option_d=d,
                    correct_option=key,
                )
            )
        count += 1
    db.session.commit()
    return count


if __name__ == "__main__":
    from app import create_app

    with create_app().app_context():
        print(f"Added {seed_exams()} exams.")
