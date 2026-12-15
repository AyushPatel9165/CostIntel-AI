# PROJECT: AI-POWERED IT PROJECT COST INTELLIGENCE & COMPANY COMPARISON PLATFORM

Act as a Principal Software Architect, Senior Full-Stack Engineer, AI/ML Engineer, Data Engineer, Product Designer, and Technical Project Manager.

Build a complete, production-oriented platform that helps clients independently determine the fair market cost of IT, Software Development, AI, Automation, Cloud, Data Engineering, Cybersecurity, and Digital Transformation projects.

This is NOT a simple price calculator, generic chatbot, or company directory.

The platform must independently calculate what a project SHOULD reasonably cost based on actual scope, engineering effort, regional developer compensation, infrastructure, software licenses, delivery complexity, quality requirements, and operational expenses.

The platform must never blindly trust a company's quotation as the correct project price.

---

# 1. CORE BUSINESS OBJECTIVE

Imagine a customer wants to hire a software development or automation company.

The customer describes their project and receives:

- Independent minimum reasonable project cost.
- Expected/fair market project cost.
- Premium/enterprise project cost.
- Estimated development timeline.
- Required developers and technical roles.
- Estimated developer hours.
- Technology stack and infrastructure requirements.
- One-time development cost.
- Monthly operational cost.
- Annual maintenance cost.
- Potential hidden expenses.
- Cost assumptions and calculation breakdown.
- Confidence level and supporting evidence.

The customer can then upload quotations from different companies.

The platform compares every quotation against its own independent estimate.

IMPORTANT:

Company quotations must NEVER become the primary source for calculating fair project cost.

The independent cost engine must calculate the project cost first. Company quotes are used only for comparison and evaluation.

# 2. INDUSTRY COVERAGE

Support different industries and service categories.

## Software & IT
- Custom Software Development
- Web Application Development
- Mobile Application Development
- SaaS Development
- Enterprise Software
- CRM and ERP Development
- API and Backend Development
- Full-Stack Development
- Legacy Software Modernization

## AI & Automation
- AI/ML Development
- Generative AI Applications
- LLM Applications
- RAG Systems
- AI Agents
- Multi-Agent Systems
- Workflow Automation
- Business Process Automation
- RPA Automation
- Chatbot Development
- Voice AI
- Document Processing Automation

## Data Engineering & Analytics
- ETL/ELT Pipelines
- Data Warehousing
- Data Lakes and Lakehouses
- Big Data Engineering
- Real-Time Data Processing
- Analytics Platforms
- Business Intelligence
- Data Migration

## Cloud & DevOps
- AWS
- Azure
- Google Cloud
- Cloud Migration
- Docker and Kubernetes
- CI/CD
- Infrastructure as Code
- Monitoring and Observability

## Security & Other Services
- Cybersecurity
- Penetration Testing
- Security Audits
- DevSecOps
- UI/UX Design
- Digital Transformation
- E-commerce
- Website Development
- IT Consulting

The system must support adding new categories without rewriting the entire application.

# 3. INDEPENDENT COST ESTIMATION ENGINE

This is the most important component.

Build a deterministic, explainable, bottom-up project costing engine.

Do not let an LLM invent prices.

The engine must calculate costs using actual project requirements and structured pricing data.

## 3.1 Requirement Analysis

Convert a client's description into structured requirements:

- Project category
- Business objective
- Functional requirements
- Non-functional requirements
- Modules and features
- User roles
- Integrations
- Data volume
- Security requirements
- Performance requirements
- Scalability
- Availability
- Deployment requirements
- Maintenance requirements
- Complexity level

## 3.2 Work Breakdown Structure

Break the project into development tasks.

Example:

An AI customer-support automation platform might require:

1. Requirement analysis
2. System architecture
3. UI/UX design
4. Frontend development
5. Backend development
6. Database development
7. LLM integration
8. RAG implementation
9. Agent orchestration
10. Authentication and authorization
11. Third-party integrations
12. Testing and quality assurance
13. Security testing
14. Deployment
15. Documentation
16. Project management

For every task calculate:

- Required role
- Estimated hours
- Complexity
- Hourly rate
- Infrastructure requirement
- Dependencies
- Risk allowance

## 3.3 Required Cost Components

Calculate separately:

A. Human Resources
- Business Analyst
- Project Manager
- Solution Architect
- UI/UX Designer
- Frontend Developer
- Backend Developer
- Full-Stack Developer
- Data Engineer
- ML Engineer
- AI Engineer
- DevOps Engineer
- QA Engineer
- Security Engineer

B. Infrastructure
- Cloud hosting
- Compute
- Storage
- Database
- Bandwidth
- Backup
- Monitoring
- Domain and SSL
- CDN

C. Software and Services
- Third-party APIs
- LLM API usage
- SaaS licenses
- Software subscriptions
- Monitoring tools
- External integrations

D. Business and Delivery Expenses
- Project management
- QA and testing
- Documentation
- Deployment
- Maintenance
- Support
- Contingency
- Taxes where applicable

## 3.4 Pricing Formula

Implement a transparent calculation engine.

Development Cost =
Sum(Role Estimated Hours × Regional Hourly Rate)

Total Project Cost =
Development Cost
+ Infrastructure Setup
+ Software Licenses
+ Third-Party Services
+ QA and Testing
+ Project Management
+ Deployment
+ Contingency
+ Applicable Taxes

Recurring Monthly Cost =
Cloud + APIs + Software Subscriptions + Monitoring + Support

Annual Cost =
12 × Monthly Operating Cost + Annual Maintenance

Never apply arbitrary multipliers without documented justification.

## 3.5 Three Price Scenarios

For each project provide:

- Minimum Reasonable Cost
- Expected/Fair Market Cost
- Premium/Enterprise Cost

Every scenario must show its assumptions.

Never present an arbitrary low-high range as an accurate market price.

Show the confidence level, data coverage, and uncertainty.

# 4. INDIA-FIRST MARKET PRICING

India must be a first-class pricing market.

Support:

- India
- United States
- United Kingdom
- Europe
- UAE
- Canada
- Australia
- Global

Within India support city-specific pricing:

- Bengaluru
- Mumbai
- Delhi NCR
- Hyderabad
- Pune
- Chennai
- Indore
- Ahmedabad
- Jaipur
- Kolkata
- Other cities

Keep separate rate structures for:

- Full-time employee compensation
- Freelancer hourly rates
- Software agency billing rates
- Consulting rates
- Enterprise vendor rates

Do not confuse employee salary with agency billing rate.

Convert annual salary into an estimated productive hourly cost only through a documented methodology that considers benefits, overhead, utilization and working hours.

Never assume all Indian cities have identical rates.

# 5. COMPANY INTELLIGENCE DATABASE

Build a comprehensive company discovery and comparison module.

Cover different types of companies:

- IT Service Companies
- Software Development Companies
- AI/ML Companies
- AI Automation Agencies
- RPA Companies
- Data Engineering Companies
- Cloud Consulting Companies
- Cybersecurity Companies
- SaaS Companies
- Digital Agencies
- Freelancers and Consultants

Each company must have an independent profile.

Company profile fields:

- Company name
- Official website
- Headquarters
- Country
- City
- Company category
- Services
- Technology specialization
- Publicly available team size
- Public portfolio
- Public case studies
- Public client references
- Public certifications
- Public partnerships
- Public pricing information
- Public reviews
- Review platform and date
- Public contact information
- Source URLs
- Last verified date
- Verification status

IMPORTANT:

Do not invent company information.

Do not fabricate clients, certifications, employee counts, reviews, projects or pricing.

Use public and legally accessible business information only.

Do not collect private login credentials, passwords, API keys or confidential company information.

Clearly distinguish:

- Verified information
- Company self-reported information
- Third-party information
- Estimated information
- Unavailable information

Every externally sourced fact must have a source URL and retrieval date.

Never treat a company directory listing as proof of service quality.

# 6. COMPANY DISCOVERY AND COMPARISON

Allow customers to search companies by:

- Industry
- Service
- Technology
- Country
- City
- Budget
- Company size
- Experience
- Public portfolio
- Certification
- Project category

Provide detailed comparison.

Compare:

- Project specialization
- Technical capabilities
- Relevant portfolio
- Public case studies
- Delivery model
- Publicly available pricing
- Reviews and review credibility
- Company location
- Support model
- Security and compliance evidence

Do not rank a company purely by its lowest price.

Create transparent scoring with explainable weights.

Missing data must not automatically mean poor quality.

Never declare a company fraudulent simply because its quotation is higher than the benchmark.

# 7. QUOTATION ANALYSIS ENGINE

Allow users to upload:

- PDF
- DOCX
- XLSX
- CSV
- Images of quotations

Extract:

- Company details
- Quoted amount
- Scope
- Modules
- Development timeline
- Team composition
- Technology stack
- Infrastructure
- Maintenance
- Payment terms
- Exclusions
- Warranty
- Support
- Recurring charges

Compare quotation with the independent estimate.

Detect:

- Potential overpricing
- Suspiciously low quotes
- Missing deliverables
- Duplicate charges
- Hidden recurring charges
- Unnecessary technology costs
- Unclear scope
- Missing testing
- Missing security
- Missing documentation
- Missing deployment
- Unrealistic timelines
- Maintenance gaps

Generate a detailed report.

Always explain why an amount is flagged.

Do not make unsupported accusations.

# 8. AI COST CONSULTANT CHATBOT

Build a complete conversational AI assistant.

The chatbot is a core product feature, not an optional widget.

Name it: AI Project Cost Consultant.

It should work like an expert IT consultant who understands project requirements, technical architecture, market rates and vendor quotations.

## Chatbot capabilities

1. Understand natural-language project descriptions.
2. Ask relevant follow-up questions.
3. Identify incomplete requirements.
4. Convert requirements into structured project scope.
5. Break scope into modules and tasks.
6. Recommend suitable technology.
7. Estimate project complexity.
8. Call the deterministic cost engine.
9. Explain the complete price breakdown.
10. Research relevant companies.
11. Compare companies.
12. Analyze uploaded quotations.
13. Identify hidden costs and missing deliverables.
14. Suggest questions to ask vendors.
15. Help negotiate project scope and pricing.
16. Generate final project reports.

## Example conversation

Customer:

"I want to build an AI automation system for my business. How much will it cost?"

Chatbot:

- Understands the business objective.
- Asks how many workflows need automation.
- Asks which applications need integration.
- Asks expected users and transaction volume.
- Asks about AI model requirements.
- Asks about deployment and security.

Then it creates a structured project specification.

It calls the cost engine.

It returns:

- Project scope
- Development effort
- Developer roles
- Technology stack
- Minimum cost
- Expected cost
- Premium cost
- Monthly running cost
- Timeline
- Assumptions
- Confidence level

The chatbot must NEVER fabricate numerical costs. All numerical project estimates must originate from the cost calculation engine or traceable pricing records.

## Chatbot architecture

Use LangGraph for orchestrating the workflow.

Create specialized agents or nodes:

- Requirement Analysis
- Scope Breakdown
- Market Research
- Cost Estimation
- ML Prediction
- Company Intelligence
- Quotation Analysis
- Technical Risk Analysis
- Final Recommendation

Use a provider abstraction so different LLM providers can be configured.

Support chat history, new conversations, conversation titles, suggested prompts, file uploads, streaming responses and source citations.

# 9. MACHINE LEARNING AND AI ARCHITECTURE

Use ML only where it provides measurable value.

Do not add frameworks merely to make the project look advanced.

## Classical Machine Learning

Use Scikit-learn:

- Linear Regression
- Ridge Regression
- Lasso Regression
- ElasticNet
- Random Forest
- Extra Trees
- XGBoost
- LightGBM
- CatBoost

Applications:

- Project effort prediction
- Project cost prediction
- Timeline prediction
- Complexity prediction
- Cost benchmark prediction

## Anomaly Detection

Use:

- Isolation Forest
- Statistical outlier detection

Application:

Detect unusual vendor quotations compared with independent project estimates.

This must produce risk indicators, not automatic fraud accusations.

## Clustering

Use:

- K-Means
- DBSCAN where appropriate

Applications:

- Project segmentation
- Company segmentation
- Pricing pattern analysis

## NLP and Semantic Search

Use:

- Sentence Transformers
- FAISS

Applications:

- Similar historical project discovery
- Requirement similarity
- Company service matching
- Technical document search

## Deep Learning

Use PyTorch when sufficient quality training data exists.

Potential applications:

- Structured project cost prediction
- Complex feature interaction modeling
- Advanced project effort prediction

Use Transformer architectures for NLP tasks only where justified.

Do not use CNN, LSTM, GRU or other architectures without a real use case and adequate data.

## Explainability and MLOps

- SHAP
- Optuna
- MLflow
- DVC
- Evidently

Implement:

- Reproducible training pipelines
- Dataset versioning
- Model versioning
- Evaluation reports
- Drift monitoring
- Model performance tracking

Metrics:

- MAE
- RMSE
- R²
- MAPE/WAPE where appropriate

Use time-based validation where historical data has a time dimension.

Avoid data leakage.

IMPORTANT:

Do not pretend models are trained if no appropriate dataset is available.

Start with deterministic estimation and sourced benchmarks.

Train ML models only when validated historical data is available.

Keep model predictions separate from calculated baseline estimates.

# 10. DATA SOURCES AND DATA ENGINEERING

Create a proper data ingestion and validation pipeline.

Maintain separate datasets for:

1. Historical software effort estimation.
2. Indian salary benchmarks.
3. Global salary benchmarks.
4. Freelancer rates.
5. Agency pricing.
6. Cloud infrastructure prices.
7. LLM and API prices.
8. Public company information.
9. Public case studies.
10. Actual historical project costs.
11. Actual project quotations where authorized.

For each dataset record:

- Dataset name
- Source URL
- License
- Region
- Currency
- Collection date
- Number of records
- Columns
- Target variable
- Unit
- Missing values
- Data quality status

Preserve original datasets.

Never mix incompatible units or project granularities blindly.

Keep USD, INR, GBP, EUR and other currencies separate with exchange-rate timestamps.

Do not manufacture historical project prices.

Build source attribution and dataset lineage.

# 11. PREMIUM UI/UX DESIGN

The UI must look like a professionally designed, premium enterprise SaaS product.

It must NOT look like a generic AI-generated template.

Avoid:

- Generic purple/pink AI gradients.
- Excessive glowing effects.
- Unnecessary glassmorphism.
- Random floating AI icons.
- Huge rounded cards everywhere.
- Excessive animations.
- Emoji-based navigation.
- Repeated dashboard templates.
- Fake statistics and fake charts.
- Unnecessary decorative elements.

Design direction:

- Modern enterprise SaaS.
- Professional financial analytics aesthetic.
- Strong typography.
- Deep navy, slate, white and restrained accent colors.
- Excellent spacing and alignment.
- Clean data visualization.
- Consistent design system.
- Responsive layouts.
- Subtle, purposeful micro-interactions.
- Accessible contrast.
- Realistic loading and empty states.

Take inspiration from the product quality of Linear, Stripe, Vercel and professional financial analytics dashboards without copying their interfaces.

Use Lucide icons consistently.

## Required screens

1. Landing Page
2. Authentication
3. Main Dashboard
4. New Project Estimator
5. Conversational Project Builder
6. AI Cost Consultant Chatbot
7. Project Scope Breakdown
8. Cost Estimation Results
9. Detailed Cost Breakdown
10. Company Discovery
11. Company Profile
12. Company Comparison
13. Quotation Upload
14. Quotation Analysis
15. Risk Analysis
16. Project Reports
17. Saved Projects
18. Chat History
19. Market Benchmark Explorer
20. Data Source Explorer
21. User Settings
22. Admin Dashboard

## Dashboard requirements

Display real backend data:

- Projects analyzed
- Total estimated project value
- Average project cost
- Cost breakdown by category
- Regional pricing comparison
- Project complexity distribution
- Company comparison activity
- Recent estimates
- Recent quotation analyses

Do not use hardcoded fake statistics.

If the database is empty, show a useful onboarding and empty state.

## Cost result screen

Display:

- Minimum estimated cost
- Expected fair cost
- Premium estimate
- Development duration
- Monthly operating expense
- Annual maintenance
- Team requirements
- Technology stack
- Cost component breakdown
- Confidence level
- Assumptions
- Supporting data sources

Include interactive charts and downloadable reports.

## Chatbot UI

Build a premium conversational workspace:

- Sidebar with conversation history.
- New Chat button.
- Project context panel.
- Main chat interface.
- Streaming responses.
- Suggested questions.
- File attachment.
- Cost estimate cards.
- Company comparison cards.
- Source citations.
- Copy and export actions.
- Responsive mobile interface.

The chatbot should feel like a real professional IT consultant, not a generic AI chat clone.

# 12. TECHNICAL STACK

Preferred architecture:

Frontend:
- Next.js
- React
- TypeScript
- Tailwind CSS
- shadcn/ui
- Lucide Icons
- Recharts

Backend:
- Python
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic

Database:
- PostgreSQL

AI:
- LangGraph
- LLM provider abstraction
- Sentence Transformers
- RAG
- FAISS

ML:
- Scikit-learn
- XGBoost
- LightGBM
- CatBoost
- PyTorch when justified
- SHAP
- MLflow

Data Engineering:
- Pandas
- NumPy
- PySpark only when scale justifies it
- Data validation pipelines

Infrastructure:
- Docker
- Docker Compose
- Environment-based configuration
- Structured logging
- Automated tests

Keep modules separate and maintain a clean architecture.

# 13. DATABASE DESIGN

Create normalized database schemas for:

- Users
- Organizations
- Projects
- Project Requirements
- Project Modules
- Tasks
- Developer Roles
- Regional Rates
- Cost Estimates
- Cost Components
- Pricing Sources
- Companies
- Company Services
- Company Locations
- Company Portfolio
- Company Reviews
- Company Verification
- Quotations
- Quotation Line Items
- Risk Findings
- Conversations
- Chat Messages
- Uploaded Documents
- Dataset Inventory
- ML Model Versions
- Audit Logs

Add proper relationships, indexes, constraints, timestamps and migrations.

# 14. SECURITY AND PRIVACY

Implement:

- Secure authentication
- Role-based access control
- Organization-level data isolation
- Secure password hashing
- File upload validation
- File size restrictions
- API rate limiting
- Input validation
- SQL injection protection
- Secure secrets management
- Audit logging
- Private document storage
- Authorization checks on every sensitive operation

Never expose uploaded client quotations or confidential project information to other users.

Do not store API keys in frontend code or source control.

# 15. REPORTING

Generate professional PDF and Excel reports.

Reports should include:

- Project overview
- Requirements
- Scope breakdown
- Estimated development effort
- Team composition
- Technology stack
- Cost breakdown
- Monthly operating costs
- Annual maintenance
- Regional benchmark
- Company comparison
- Quotation analysis
- Risks
- Assumptions
- Source references
- Confidence level

# 16. ADMIN AND DATA MANAGEMENT

Build an admin interface to manage:

- Company records
- Public pricing sources
- Salary benchmarks
- Regional rates
- Cloud pricing
- API pricing
- Dataset inventory
- Data freshness
- Source verification
- ML models
- User access
- Audit logs

Support manual data entry, CSV imports and controlled ingestion jobs.

Show last updated and verification status for each data source.

# 17. ENGINEERING QUALITY

This must be a functional application, not just a frontend prototype.

Requirements:

- Modular code
- Reusable components
- Type safety
- Pydantic validation
- Proper error handling
- Structured logging
- Unit tests
- Integration tests
- API documentation
- Database migrations
- Environment configuration
- Loading states
- Error states
- Empty states
- Responsive layouts

Do not use mock data in production features.

If temporary sample data is needed for development, clearly label it as demo data and keep it separate from real market data.

Do not display unverified companies as verified companies.

# 18. DEVELOPMENT WORKFLOW

Before writing code:

1. Inspect the entire existing repository.
2. Understand the current architecture and dependencies.
3. Identify existing features and reusable code.
4. Inspect the available datasets and their licenses.
5. Check existing frontend and backend.
6. Identify missing components.
7. Prepare an implementation plan.
8. Prepare the database schema.
9. Prepare API contracts.
10. Prepare UI screen structure.

Do not blindly overwrite existing files.

Do not remove working features.

Implement in phases:

Phase 1: Project architecture, database and authentication.

Phase 2: Independent deterministic cost estimation engine.

Phase 3: Project requirement analyzer and scope breakdown.

Phase 4: India-first and global pricing data management.

Phase 5: Company intelligence and company discovery.

Phase 6: Quotation upload and comparison.

Phase 7: AI chatbot with LangGraph and tool calling.

Phase 8: RAG and verified source retrieval.

Phase 9: ML training and prediction pipelines when sufficient data is available.

Phase 10: Dashboard, reporting and admin interface.

Phase 11: Security, testing, performance and deployment.

At the end of every phase:

- Run the application.
- Test all implemented functionality.
- Fix errors.
- Update documentation.
- Report completed and pending work.

# 19. COST AND API POLICY

Prefer free and local development tools.

Do not activate paid APIs, paid cloud resources, subscriptions or services without my explicit approval.

Before any potentially chargeable action, explain:

- Service name
- Expected cost
- Free/local alternative
- Whether payment information is required

Use a configurable provider abstraction for LLMs.

Do not make the entire platform dependent on one paid LLM API.

# 20. FINAL ACCEPTANCE CRITERIA

The final application must allow a real client to:

1. Register and log in.
2. Create a project.
3. Describe requirements using natural language.
4. Chat with the AI Project Cost Consultant.
5. Receive structured requirements and scope.
6. Get an independent cost estimate.
7. See complete cost calculations.
8. Understand India-specific and global pricing.
9. Discover relevant IT and automation companies.
10. View detailed company profiles.
11. Compare multiple companies.
12. Upload vendor quotations.
13. Analyze pricing differences.
14. Identify missing deliverables and hidden costs.
15. Generate professional reports.
16. Save and revisit previous projects and conversations.

The most important principle:

THE PLATFORM MUST ESTIMATE WHAT A PROJECT SHOULD REASONABLY COST, NOT WHAT A COMPANY WANTS TO CHARGE.

Accuracy, transparency, verifiable data, explainability, usability and professional design are more important than adding unnecessary AI frameworks.

First inspect the existing repository and provide the implementation plan. Do not start a blind rewrite. Then implement the application phase by phase.