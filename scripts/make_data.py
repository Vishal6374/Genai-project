"""Regenerates the sample JDs and the FAQ PDF. All data is fictional."""
from pathlib import Path
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph
D = Path(__file__).resolve().parent.parent / "data"
ROLES = """Backend Python Engineer|7.0|Python,FastAPI,SQL,Git,REST APIs|Docker,Redis,MCP
Java Backend Developer|7.0|Java,Spring Boot,SQL,Git,REST APIs|Kafka,Microservices
Frontend React Developer|6.5|JavaScript,React,HTML,CSS,Git|TypeScript,Webpack
Full Stack Developer|7.0|JavaScript,React,Node.js,MongoDB,Git|Docker,GraphQL
Data Analyst|6.5|SQL,Excel,Python,Statistics|Power BI,Tableau
Data Engineer|7.5|Python,SQL,ETL,Apache Spark|Kafka,Apache Airflow
Machine Learning Engineer|8.0|Python,Machine learning,NumPy,Pandas,SQL|PyTorch,MLOps
DevOps Engineer|7.0|Linux,Docker,Git,CI/CD|Kubernetes,Terraform
Cloud Engineer|7.0|Linux,Microsoft Azure,Computer networking,Python|Kubernetes,Terraform
QA Automation Engineer|6.5|Java,Selenium,SQL,Git|Jenkins,Postman
Android Developer|7.0|Kotlin,Android,Git,REST APIs|Jetpack Compose,Firebase
iOS Developer|7.0|Swift,Xcode,Git,REST APIs|SwiftUI,Firebase
Cybersecurity Analyst|7.0|Computer networking,Linux,Python,Cryptography|SIEM,Penetration testing
Embedded Software Engineer|7.0|C,C++,Microcontrollers,RTOS|CAN bus,Linux
Site Reliability Engineer|7.5|Linux,Python,Computer networking,Git|Prometheus,Kubernetes
Database Administrator|6.5|SQL,PostgreSQL,Linux|Database replication,Redis
Business Analyst|6.0|SQL,Excel,Requirements analysis|Jira,Power BI
UI UX Designer|6.0|Figma,Wireframing,User research|HTML,CSS
Game Developer|6.5|C++,C#,Unity,Git|Unreal Engine,Shaders
Blockchain Developer|7.5|Solidity,JavaScript,Cryptography,Git|Ethereum,Web3
Generative AI Engineer|7.5|Python,REST APIs,Git,SQL|LangChain,Vector database,MCP
Technical Support Engineer|6.0|Computer networking,Linux,SQL|ITIL,Microsoft Azure
Salesforce Developer|6.5|Java,SQL,Apex|Lightning Web Components,Salesforce
Systems Software Engineer|8.0|C++,Operating systems,Data structures,Git|Compilers,Rust"""
for i, line in enumerate(ROLES.splitlines(), 1):
    role, cgpa, req, nice = line.split("|")
    slug = role.lower().replace(" ", "_")
    (D / "jds" / f"jd_{i:02d}_{slug}.md").write_text(
        f"# Role: {role}\n- Required Skills: {req.replace(',', ', ')}\n- Nice-to-Have Skills: {nice.replace(',', ', ')}\n"
        f"- Eligibility: minimum CGPA {cgpa}, 0 active backlogs, 2027 batch\n", encoding="utf-8")
FAQ = ["Company Placement FAQ and Eligibility (sample data)",
 "General minimum CGPA is 7.0; where a job description states its own minimum CGPA, the job description applies.",
 "No active standing arrears or backlogs are allowed at the time of the online assessment.",
 "Eligible batch: final-year B.E./B.Tech students graduating in 2027.",
 "Interview rounds: 1) Online Assessment, 2) Technical Round, 3) Managerial and HR Round.",
 "Preparation: revise data structures, SQL and your projects before the Technical Round.",
 "Salary packages and drive or interview dates are not listed in this document."]
s = getSampleStyleSheet()
SimpleDocTemplate(str(D / "company_faq.pdf")).build([Paragraph(x, s["Normal"]) for x in FAQ])
