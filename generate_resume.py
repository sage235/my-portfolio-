import zlib


CHAR_WIDTHS = {
    " ": 278, "!": 278, '"': 355, "#": 556, "$": 556, "%": 889, "&": 667, "'": 222,
    "(": 333, ")": 333, "*": 389, "+": 584, ",": 278, "-": 333, ".": 278, "/": 278,
    "0": 556, "1": 556, "2": 556, "3": 556, "4": 556, "5": 556, "6": 556, "7": 556,
    "8": 556, "9": 556, ":": 278, ";": 278, "<": 584, "=": 584, ">": 584, "?": 556,
    "@": 1015, "A": 667, "B": 667, "C": 722, "D": 722, "E": 667, "F": 611, "G": 778,
    "H": 722, "I": 278, "J": 500, "K": 667, "L": 556, "M": 833, "N": 722, "O": 778,
    "P": 667, "Q": 778, "R": 722, "S": 667, "T": 611, "U": 722, "V": 667, "W": 944,
    "X": 667, "Y": 667, "Z": 611, "[": 278, "\\": 278, "]": 278, "^": 469, "_": 556,
    "`": 222, "a": 556, "b": 556, "c": 500, "d": 556, "e": 556, "f": 278, "g": 556,
    "h": 556, "i": 222, "j": 222, "k": 500, "l": 222, "m": 833, "n": 556, "o": 556,
    "p": 556, "q": 556, "r": 333, "s": 500, "t": 278, "u": 556, "v": 500, "w": 722,
    "x": 500, "y": 500, "z": 500, "{": 334, "|": 260, "}": 334, "~": 584,
}


def text_width(text, font, size):
    factor = 1.05 if font == "F1" else 1.0
    return sum(CHAR_WIDTHS.get(char, 556) for char in text) * size / 1000 * factor


def wrap_text(text, font, size, max_width):
    lines = []
    current = ""
    for word in text.split():
        if text_width(word, font, size) > max_width:
            parts = []
            part = ""
            for char in word:
                if part and text_width(part + char, font, size) > max_width:
                    parts.append(part)
                    part = ""
                part += char
            if part:
                parts.append(part)
        else:
            parts = [word]

        for part in parts:
            candidate = f"{current} {part}".strip()
            if current and text_width(candidate, font, size) > max_width:
                lines.append(current)
                current = part
            else:
                current = candidate
    if current:
        lines.append(current)
    return lines


class ResumeBuilder:
    def __init__(self, width=612, height=792):
        self.width = width
        self.height = height
        self.stream = []

    def text(self, font, size, x, y, value):
        clean = value.encode("cp1252", errors="replace").decode("cp1252")
        clean = clean.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        self.stream.extend([
            "0 0 0 rg",
            "BT",
            f"/{font} {size:.2f} Tf",
            f"1 0 0 1 {x:.2f} {y:.2f} Tm",
            f"({clean}) Tj",
            "ET",
        ])

    def build(self, output_path):
        content = zlib.compress("\n".join(self.stream).encode("cp1252"))
        objects = {
            1: b"<< /Type /Catalog /Pages 2 0 R >>",
            2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >>",
            4: f"<< /Length {len(content)} /Filter /FlateDecode >>\nstream\n".encode("latin1") + content + b"\nendstream",
            5: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
            6: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        }

        output = [b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"]
        offsets = {}
        length = len(output[0])
        for object_id, body in objects.items():
            offsets[object_id] = length
            chunk = f"{object_id} 0 obj\n".encode("latin1") + body + b"\nendobj\n"
            output.append(chunk)
            length += len(chunk)

        xref_position = length
        output.append(b"xref\n0 7\n0000000000 65535 f \n")
        for object_id in range(1, 7):
            output.append(f"{offsets[object_id]:010d} 00000 n \n".encode("latin1"))
        output.append(
            f"trailer\n<< /Size 7 /Root 1 0 R >>\nstartxref\n{xref_position}\n%%EOF\n".encode("latin1")
        )

        with open(output_path, "wb") as resume_file:
            resume_file.write(b"".join(output))
        print(f"Generated {output_path} ({len(b''.join(output))} bytes).")


def generate():
    pdf = ResumeBuilder()
    left = 42
    right = 570
    max_width = right - left
    y = 754

    def paragraph(value, font="F2", size=9.0, leading=11.2, x=left, width=max_width):
        nonlocal y
        for line in wrap_text(value, font, size, width):
            pdf.text(font, size, x, y, line)
            y -= leading

    def section(title):
        nonlocal y
        y -= 4
        pdf.text("F1", 10.0, left, y, title.upper())
        y -= 14

    def project(name, technologies, details, url):
        nonlocal y
        pdf.text("F1", 9.2, left, y, name)
        y -= 11
        paragraph(f"Technologies: {technologies}", size=8.5, leading=10.4)
        for detail in details:
            paragraph(f"- {detail}", size=8.8, leading=10.6, x=left + 8, width=max_width - 8)
        paragraph(f"GitHub: {url}", size=8.3, leading=10.0)
        y -= 2

    pdf.text("F1", 19.0, left, y, "ASDODJI LE SAGE")
    location = "Kigali, Rwanda"
    pdf.text("F2", 9.0, right - text_width(location, "F2", 9.0), y + 2, location)
    y -= 22
    pdf.text("F1", 10.0, left, y, "SOFTWARE ENGINEERING STUDENT | BACKEND DEVELOPER")
    y -= 14
    paragraph(
        "lesageasdodji@gmail.com | +250 735 562 281 | LinkedIn: linkedin.com/in/le-sage-asdodji",
        size=8.4,
        leading=10.2,
    )
    paragraph(
        "GitHub: github.com/sage235 | Portfolio: sage235.github.io/my-portfolio-",
        size=8.4,
        leading=10.2,
    )

    section("Professional Summary")
    paragraph(
        "Software Engineering student at the Adventist University of Central Africa (AUCA) in Kigali, Rwanda, "
        "expected to graduate in 2027. Focused on backend development using Java, Spring Boot, REST APIs, and "
        "relational databases. Personal projects include pharmaceutical search and ordering, a digital wallet, "
        "restaurant operations, rental management, and hotel booking systems.",
    )

    section("Technical Skills")
    skills = [
        ("Programming Languages", "Java (17/21), Python, PHP, JavaScript, SQL"),
        ("Backend", "Spring Boot, Spring Security, JPA/Hibernate, REST APIs, Microservices"),
        ("Databases", "PostgreSQL, MySQL, MongoDB, Database Normalization"),
        ("Tools and Practices", "Git, GitHub Actions, Maven, Postman, Agile/Scrum, Unit Testing, Quality Assurance"),
        ("Systems and Security", "Linux CLI, Windows Administration, OS Hardening, VAPT Fundamentals"),
        ("Languages", "French (Native), English (Professional Working Proficiency)"),
    ]
    for label, skills_text in skills:
        paragraph(f"{label}: {skills_text}", size=8.8, leading=10.6)

    section("Selected Projects")
    project(
        "Pharma Finder",
        "Java, Spring Boot, PostgreSQL, REST APIs",
        [
            "Built a platform for searching prescription medicines and finding nearby pharmacies.",
            "Designed PostgreSQL schemas and RESTful order endpoints for inventory checks and delivery dispatch.",
        ],
        "github.com/sage235/pharmaback",
    )
    project(
        "LockSave - Secure Digital Wallet",
        "Java, Spring Boot, Spring Security",
        [
            "Developed a digital wallet using double-entry accounting, atomic transactions, and balance guarantees.",
            "Implemented authentication, cryptographic safeguards, and role-based authorization.",
        ],
        "github.com/sage235/locksave",
    )
    project(
        "Restaurant Management Platform",
        "Java, Spring Boot, REST APIs, SQL",
        ["Built backend services for menu management, order workflows, and billing analytics."],
        "github.com/sage235/restaurant-backend",
    )
    project(
        "Rent House Management Platform",
        "Spring Boot, PostgreSQL, Hibernate, RBAC",
        ["Built rental management features including hierarchical locations, role-based access, and lease contracts."],
        "github.com/sage235",
    )
    project(
        "Hotel Management and Booking System",
        "PHP, MySQL",
        ["Developed room availability, guest authentication, and management analytics features."],
        "github.com/sage235",
    )
    project(
        "Football Data Analytics and VAPT Security Lab",
        "Python, Pandas, Linux",
        ["Created ETL and statistical visualization pipelines and performed network vulnerability assessments."],
        "github.com/sage235",
    )

    section("Education")
    pdf.text("F1", 9.2, left, y, "Bachelor of Software Engineering (BSc.)")
    pdf.text("F2", 8.8, right - text_width("2023 - 2027 (Expected)", "F2", 8.8), y, "2023 - 2027 (Expected)")
    y -= 11
    paragraph("Adventist University of Central Africa (AUCA) | Kigali, Rwanda", size=8.8, leading=10.6)
    paragraph(
        "Relevant coursework: Data Structures and Algorithms, Advanced Databases, Network Security, "
        "Software Testing and QA, Enterprise Systems Development",
        size=8.6,
        leading=10.2,
    )

    section("Certifications")
    certifications = [
        "Python Essentials 1 - Cisco Networking Academy and Python Institute - 08 Nov 2026",
        "Freelancer Academy Certificate of Achievement - ALX Africa - 26 Oct 2026",
        "Operating Systems Basics - Cisco Networking Academy - 24 Oct 2026",
        "Computer Hardware Basics - Cisco Networking Academy - 13 Jun 2024",
    ]
    for certification in certifications:
        paragraph(certification, size=8.6, leading=10.2)

    if y < 36:
        raise ValueError(f"Resume content exceeds the one-page layout (bottom position: {y:.1f}).")

    print(f"Final vertical position Y = {y:.1f} (minimum bottom margin: 36.0)")
    pdf.build("ASDODJI_Le_Sage_Resume.pdf")


if __name__ == "__main__":
    generate()
