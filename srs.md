VibeStudyAI — Software Requirements Specification (SRS)
Product specification · Version 1.0
VibeStudyAI
Personal Academic Intelligence & Autonomous Learning Platform
An open academic ecosystem powered by AI agents, hierarchical knowledge, persistent student memory, contextual retrieval and personalized learning intelligence.


Document information	Specification
Product	VibeStudyAI
Document	Software Requirements Specification
Version	1.0
Product type	AI-powered SaaS / EdTech
Application	Responsive web application / PWA
Architecture	Modular AI platform
Primary users	Independent students
Knowledge model	Global + Personal + Shared Academic
AI model	Multi-model, agentic AI
Monetization	Free allowance + usage credits + subscriptions
Development approach	Modular, API-first
1. Introduction
1.1 Purpose
VibeStudyAI is an AI-powered academic platform designed to provide students with a personalized, context-aware and continuously evolving learning environment.

Unlike traditional AI chatbots, VibeStudyAI will not treat every conversation as an isolated question-answer interaction.

It will maintain an evolving understanding of each student's:
- Academic background.
- Courses and subjects.
- Topics and chapters.
- Uploaded learning materials.
- Faculty teaching methods.
- Learning preferences.
- Academic progress.
- Previous questions and solutions.
- Assignments and projects.
- Knowledge gaps.
- Personal learning objectives.
- Preferred explanation styles.
The platform will use this information to generate responses that are relevant to the student's current academic situation.

The system will also maintain a structured academic knowledge ecosystem where information contributed by students can, with appropriate permissions and verification, improve shared knowledge collections.

The long-term objective is to create an AI system that understands not only what a student asks, but also:
1. What the student is currently studying.
2. What the student already understands.
3. What they are trying to accomplish.
4. Which academic materials are relevant.
5. How their instructors approach the subject.
6. What methods and explanation formats work best.
7. What they should learn or accomplish next.
1.2 Product vision
VibeStudyAI is a continuously learning academic environment that organizes a student's entire academic world and makes AI assistance contextually intelligent.

A student should be able to enter the platform without belonging to a registered university.

They can create their own courses, upload their materials, define topics, ask questions, complete academic tasks and develop a personal academic knowledge base.

As the ecosystem grows, the platform will connect compatible academic knowledge across students, courses, subjects and institutions without exposing private student information.
1.3 Core product principles
Principle	Requirement
Student-first	Students can start independently.
Context-aware	Responses consider academic context.
Memory-driven	The system maintains evolving student memory.
Knowledge-connected	Related academic information is interconnected.
Agentic	AI agents organize and maintain information.
Source-grounded	Academic responses use traceable references.
Adaptive	Explanations adapt to learning preferences.
Open ecosystem	Knowledge can grow beyond institutional boundaries.
Privacy-first	Personal knowledge is not automatically public.
Cost-efficient	AI resources are allocated according to task complexity.
1.4 Scope
The software will include:
- AI conversational interface.
- Student account and profile management.
- Personal academic workspace.
- Course and topic management.
- Academic document management.
- Hierarchical knowledge architecture.
- Retrieval-augmented generation (RAG).
- Persistent student memory.
- Student persona intelligence.
- Autonomous AI agents.
- Faculty and teaching-style intelligence.
- Academic question-answer knowledge bank.
- Assignment and report assistance.
- Mathematical problem-solving.
- Programming and technical assistance.
- Exam preparation.
- Project planning.
- Academic research assistance.
- Knowledge contribution and verification.
- Credit-based billing.
- Administrative and platform management.
1.5 Out of scope for initial release
The following may be supported in later versions:
- Full university ERP integration.
- Official university examination administration.
- Native Android and iOS applications.
- Institutional student information system synchronization.
- Automated faculty grading.
- Official academic certification.
- University-wide learning management system replacement.
2. Product overview
2.1 Product structure
VibeStudyAI will consist of six interconnected primary systems.
01. Conversational Intelligence

The primary student interface for academic questions, discussions and tasks.

02. Academic Knowledge Ecosystem

Global knowledge, personal knowledge, course materials, question banks and verified contributions.

03. Student Intelligence & Memory

Student persona, persistent memory, learning preferences, academic state and progress.

04. Autonomous Agent System

Background agents responsible for organizing, analyzing, updating and maintaining student context.

05. Academic Execution Engine

Assignments, mathematical solutions, reports, coding, research and examination preparation.

06. Billing & Resource Management

AI model routing, credit management, usage monitoring and subscription management.


2.2 Primary product experience
The primary interface will resemble a modern AI chat application.

Students should be able to:
1. Open the application.
2. Start a conversation immediately.
3. Ask any academic question.
4. Upload documents or images.
5. Select a course or academic project.
6. Receive contextually relevant responses.
7. Continue asking follow-up questions without repeating previous context.
8. Allow the AI to update relevant academic memory in the background.
9. Access previous conversations and generated materials.
10. Continue work from where they previously stopped.
The platform should not require students to configure complex RAG settings, embeddings or AI agents manually.

The complexity should remain inside the system.
3. User roles and permissions
3.1 System actors
The platform will support the following actors.
Actor	Description
Guest	Can explore the platform and use permitted limited functionality.
Student	Primary platform user with personal academic workspace.
Contributor	Student who voluntarily contributes shareable academic knowledge.
Verified Contributor	Contributor whose submissions have earned verification.
Moderator	Reviews and manages shared academic submissions.
Administrator	Manages the platform and its configuration.
AI Agent	Performs authorized background and academic operations.
Faculty / Academic Reviewer	Optional future role for validating course and teaching materials.
A student may simultaneously act as a contributor.
3.2 Open registration
The application must not require a university affiliation.

Students can register using:
- Email.
- Password.
- Supported social authentication.
- Optional mobile number.
After registration, they may optionally provide:
- Full name or preferred name.
- Country.
- University.
- Department.
- Academic program.
- Current semester.
- Academic year.
- Courses.
- Learning objectives.
- Preferred language.
- Preferred explanation style.
All additional information must be optional unless necessary for a particular operation.
3.3 Permission principles
The system must distinguish between:
- Private student information.
- Personal academic materials.
- Shared academic contributions.
- Publicly available academic information.
- Officially verified academic materials.
A student uploading a lecture PDF does not automatically authorize the platform to distribute it to other students.

A student may explicitly choose to:
1. Keep a document private.
2. Share it with selected collaborators.
3. Submit an approved contribution to the shared knowledge ecosystem.
Changing a document's visibility must not silently change the visibility of its existing conversation history or personal memories.
4. Functional requirements
This section defines the expected functional behaviour of the software.
4.1 Module A — Authentication and Student Profile
Module ID: AUTH
AUTH-001: Student registration
The system shall allow students to create an account without selecting a university.
AUTH-002: Student profile
The system shall maintain a structured academic profile.
AUTH-003: Profile updates
Students shall be able to update their academic information at any time.
AUTH-004: Profile completeness
The system shall identify missing information that could improve academic personalization without blocking general usage.
AUTH-005: Multiple academic contexts
Students shall be able to maintain multiple academic programs, institutions or learning contexts when necessary.
AUTH-006: Privacy settings
Students shall control which profile information is private, shareable or visible to collaborators.
AUTH-007: Account export
Students shall be able to export their personal academic data.
AUTH-008: Account deletion
Students shall be able to request account deletion and receive clear information about associated files, memory, conversations and retention policies.
4.2 Module B — Conversational AI Interface
Module ID: CHAT

The chat interface is the central product experience.
academica-ai.com.ar


CHAT-001: Create conversation
Students shall be able to start a new conversation from the main interface.
CHAT-002: Conversation history
The system shall save conversations and allow students to reopen them.
CHAT-003: Streaming responses
AI responses shall be streamed progressively.
CHAT-004: Follow-up context
The AI shall preserve relevant context from previous messages in the same conversation.
CHAT-005: Global conversation context
The AI shall optionally access relevant long-term student memory and academic context across conversations.
CHAT-006: Course selection
Students shall be able to associate a conversation with a particular course.
CHAT-007: Topic selection
Students shall be able to associate conversations with course topics or subtopics.
CHAT-008: File attachments
The interface shall support:
- PDF.
- DOCX.
- PPTX.
- TXT.
- Images.
- CSV and spreadsheets.
- Supported programming files.
CHAT-009: Image understanding
The AI shall interpret uploaded academic images, including diagrams, equations, handwritten questions and screenshots, subject to recognition confidence.
CHAT-010: Response regeneration
Students shall be able to regenerate an answer.
CHAT-011: Response editing
Students shall be able to edit their own messages.

Editing a previous message shall create a new conversation branch or clearly invalidate downstream context derived from the edited message.
CHAT-012: Message actions
Students shall be able to:
- Copy.
- Save.
- Bookmark.
- Regenerate.
- Rate.
- Report an issue.
- Convert an answer into personal notes.
- Add an answer to a study collection.
CHAT-013: Source display
When an answer uses academic sources, the interface shall display references to relevant documents, sections and pages.
CHAT-014: Multiple explanation styles
Students shall be able to request:
- Simple explanation.
- Detailed explanation.
- Faculty-style explanation.
- Mathematical derivation.
- Exam-oriented explanation.
- Short revision notes.
- Examples and analogies.
CHAT-015: Conversation continuation
Students shall be able to resume an earlier conversation with its relevant context.
CHAT-016: Conversation organization
Conversations shall be organizable by course, project, topic and custom folders.
CHAT-017: Context indicator
The interface should show the active course, project or knowledge context being used.
CHAT-018: Uncertainty handling
The AI shall distinguish verified information, inferred explanations and uncertain results instead of presenting every generated answer as authoritative.
4.3 Module C — Personal Academic Workspace
Module ID: WORKSPACE

This module allows students to create their own academic environment.
dribbble.com


WORKSPACE-001: Create course
Students shall be able to create courses manually.

A course may contain:
- Course name.
- Course code.
- Department.
- Institution.
- Semester.
- Academic year.
- Instructor.
- Description.
- Course objectives.
- Credit hours.
- Course outline.
All fields other than the course name should be optional where appropriate.
WORKSPACE-002: Course outline
Students shall be able to create or upload course outlines.
WORKSPACE-003: Topic hierarchy
Students shall be able to create topics and subtopics.

Example:

Numerical Methods
│
├── 01. Introduction
│
├── 02. Error Analysis
│
├── 03. Root Finding Methods
│   ├── Bisection Method
│   ├── False Position Method
│   └── Newton-Raphson Method
│
├── 04. Interpolation
│   ├── Lagrange Interpolation
│   └── Newton Interpolation
│
├── 05. Numerical Integration
│
└── 06. Linear Systems
    ├── Gaussian Elimination
    └── Gauss-Seidel Method



WORKSPACE-004: Course materials
Students shall be able to upload materials into specific courses or topics.
WORKSPACE-005: Course activity
The system shall record course-related academic activity.
WORKSPACE-006: Topic status
Each topic shall support statuses such as:
- Not started.
- Learning.
- Practicing.
- Needs revision.
- Understood.
- Completed.
The AI may recommend changes, but important student progress updates should be confirmable and reversible.
WORKSPACE-007: Course dashboard
The dashboard shall display:
- Course information.
- Total topics.
- Studied topics.
- Unfinished topics.
- Available materials.
- Related conversations.
- Assignments.
- Upcoming tasks.
- Study progress.
WORKSPACE-008: Course relationships
The system shall allow students to link related topics across multiple courses.

Example:

Numerical Methods → Matrix Operations → Linear Algebra.
WORKSPACE-009: Independent courses
Courses shall exist independently of institutional registration.

A course created by one student must not automatically become an official course for other students.
WORKSPACE-010: Course duplication and templates
Students shall be able to duplicate a course structure or use an existing public template.
5. Academic Knowledge Ecosystem
Module ID: KNOWLEDGE

This is the central infrastructure of VibeStudyAI.

The platform must not implement a single undifferentiated RAG database.

Instead, it shall implement a hierarchical, interconnected, permission-aware academic knowledge ecosystem.
5.1 Knowledge architecture
The knowledge ecosystem shall contain five major layers.
Layer 01 — Global Knowledge
Shared academic concepts and general knowledge.
- Mathematical concepts.
- Programming concepts.
- Engineering theories.
- Business principles.
- Scientific knowledge.
- General explanations.
- Verified academic references.

Layer 02 — Academic Community Knowledge
Knowledge contributed by students and approved community members.
- Question-answer collections.
- Solved examples.
- Alternative solution methods.
- Study notes.
- Shared learning materials.
- Verified contributions.

Layer 03 — Institutional Knowledge
Optional university, department and course ecosystems.
- University curricula.
- Course-specific structures.
- Faculty materials.
- Official examination formats.
- Institutional references.

Layer 04 — Personal Academic Knowledge
Each student's independent and private academic world.
- Personal courses.
- Private documents.
- Individual notes.
- Assignments.
- Personal solutions.
- Conversation-derived information.

Layer 05 — Student Intelligence
Knowledge about the student and their learning journey.
- Persona.
- Preferences.
- Academic level.
- Current learning state.
- Knowledge gaps.
- Progress.
- Goals and active tasks.


These layers shall remain logically separated while supporting controlled cross-layer retrieval.
Critical data-sharing rule
When a student adds a new topic, question or solution, the system should identify whether similar information already exists in the shared ecosystem.

It should not simply copy the entire personal document into global knowledge.

Instead:
1. Identify the academic concept.
2. Identify the course context.
3. Extract relevant reusable information.
4. Preserve the original source and ownership.
5. Check permissions.
6. Detect duplicates.
7. Validate the extracted information.
8. Store approved reusable knowledge separately from private source material.
The personal source remains private unless explicitly shared.
5.2 Global concept registry
Requirement ID: KNOW-001

The system shall maintain a global academic concept registry.

A concept represents an identifiable academic subject or idea.

Example:
Global concept
Lagrange Interpolation

Concept ID: CON-MATH-000184

Related concepts
- Polynomial interpolation.
- Newton interpolation.
- Numerical approximation.
- Divided differences.
- Error estimation.
Knowledge associations
- Numerical Methods.
- Applied Mathematics.
- Computational Mathematics.
- Engineering Mathematics.

A concept should be independent of a student's course.

For example, Lagrange Interpolation may appear in 100 different courses.

Instead of creating 100 disconnected global concepts, the platform shall connect those courses to one canonical concept while preserving course-specific teaching contexts.
5.3 Course-topic mapping
Requirement ID: KNOW-002

Every student-created topic should be eligible for mapping to a global concept.

Example:

A student creates:

Numerical Methods → Chapter 4 → Lagrange Interpolation

The system:
1. Extracts the topic name.
2. Identifies its semantic meaning.
3. Searches the global concept registry.
4. Finds matching or related concepts.
5. Suggests a canonical concept.
6. Records the student's original topic name.
7. Creates a relationship between the course topic and global concept.
If no suitable concept exists, the system shall create a candidate concept for further review.

The student should not need to understand concept IDs or knowledge graph terminology.
5.4 Question and answer knowledge bank
Requirement ID: KNOW-003

The platform shall maintain a searchable repository of academic questions, explanations, worked examples and alternative solution methods.

This is particularly important to your product vision.

Consider a global concept such as Gaussian Elimination.

The knowledge system may contain:
- Definition and theory.
- Multiple mathematical explanations.
- Different solution methods.
- Different faculty notations.
- Different numerical examples.
- Common mistakes.
- Short examination answers.
- Detailed derivations.
- Programming implementations.
- Previous questions.
- Verified worked solutions.
A single concept can have hundreds of related knowledge records.
Knowledge record structure

{
  "concept": "Gaussian Elimination",
  "record_type": "worked_solution",
  "subject": "Numerical Methods",
  "difficulty": "intermediate",
  "solution_method": "partial_pivoting",
  "explanation_style": "step_by_step",
  "mathematical_notation": "matrix_form",
  "source_type": "student_contribution",
  "verification_status": "pending",
  "content": "...",
  "related_concepts": [
    "linear_systems",
    "matrix_operations",
    "pivoting"
  ]
}



Each knowledge record should also support:
- Original source.
- Source ownership.
- Course association.
- Faculty association where applicable.
- Language.
- Version.
- Verification status.
- Accuracy feedback.
- Similarity links.
- Creation timestamp.
- Last verification timestamp.
Multiple answer styles
The system must not assume there is one universal best explanation.

For example, the same mathematical question may have:
1. A concise answer.
2. A beginner-friendly explanation.
3. A faculty-style explanation.
4. A tabular solution.
5. A formula-based solution.
6. A detailed derivation.
7. An exam-oriented solution.
The system should retrieve these as alternative exemplars.

It should select the most suitable explanation according to:
- Student preference.
- Faculty method.
- Course context.
- Problem structure.
- Student's current knowledge level.
- Explicit instructions.
The AI should not copy an unrelated worked solution simply because its embedding similarity is high. It must compare the actual mathematical problem, assumptions and method.
5.5 Knowledge relationships
Requirement ID: KNOW-004

The system shall maintain relationships between knowledge objects.

Supported relationships should include:
Relationship	Meaning
Related to	Semantically related concept
Prerequisite of	Required before another concept
Part of	Belongs to a larger topic
Example of	Demonstrates a concept
Solves	Provides a solution to a question
Alternative method of	Different approach to the same problem
Derived from	Based on another source
Contradicts	Conflicts with another claim
Used in	Applied in a particular course
Taught by	Associated with a teaching source
This will form the foundation of the Academic Knowledge Graph.
5.6 Knowledge deduplication
Requirement ID: KNOW-005

The system shall identify semantically similar records.

Duplicate detection should consider:
- Text similarity.
- Mathematical expression similarity.
- Topic identity.
- Question structure.
- Solution method.
- Source information.
The system must not delete unique explanations merely because they discuss the same concept.

Instead, it should connect related records and retain their individual methods and provenance.
5.7 Knowledge quality and verification
Requirement ID: KNOW-006

Shared knowledge must have an explicit quality status.

Suggested statuses:
- Submitted.
- Processing.
- Pending verification.
- Verified.
- Community-reviewed.
- Flagged.
- Rejected.
- Deprecated.
The system should separately track:
- Source credibility.
- Mathematical correctness.
- Explanation quality.
- Academic relevance.
- Community feedback.
An AI-generated answer is not automatically an academically verified answer.
5.8 Knowledge versioning
Requirement ID: KNOW-007

The system shall preserve knowledge history.

If a student corrects a solution or a moderator updates a shared record, the previous version should remain auditable.

The platform shall track:
- What changed.
- Who changed it.
- Why it changed.
- When it changed.
- Whether the update passed verification.
5.9 Knowledge contribution workflow
Requirement ID: KNOW-008

Student contributions shall follow a controlled process.
#chatgpt-mermaid-_r_od_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(237, 237, 237);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-_r_od_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_od_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_od_ .error-icon{fill:rgb(48, 48, 48);}#chatgpt-mermaid-_r_od_ .error-text{fill:rgb(237, 237, 237);stroke:rgb(237, 237, 237);}#chatgpt-mermaid-_r_od_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-_r_od_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-_r_od_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-_r_od_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-_r_od_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-_r_od_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-_r_od_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_od_ .marker.cross{stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_od_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-_r_od_ p{margin:0;}#chatgpt-mermaid-_r_od_ .label{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_od_ .cluster-label text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_od_ .cluster-label span{color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_od_ .cluster-label span p{background-color:transparent;}#chatgpt-mermaid-_r_od_ .label text,#chatgpt-mermaid-_r_od_ span{fill:rgb(237, 237, 237);color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_od_ .node rect,#chatgpt-mermaid-_r_od_ .node circle,#chatgpt-mermaid-_r_od_ .node ellipse,#chatgpt-mermaid-_r_od_ .node polygon,#chatgpt-mermaid-_r_od_ .node path{fill:rgb(9, 23, 44);stroke:rgb(31, 78, 148);stroke-width:1px;}#chatgpt-mermaid-_r_od_ .rough-node .label text,#chatgpt-mermaid-_r_od_ .node .label text,#chatgpt-mermaid-_r_od_ .image-shape .label,#chatgpt-mermaid-_r_od_ .icon-shape .label{text-anchor:middle;}#chatgpt-mermaid-_r_od_ .node .katex path{fill:#000;stroke:#000;stroke-width:1px;}#chatgpt-mermaid-_r_od_ .rough-node .label,#chatgpt-mermaid-_r_od_ .node .label,#chatgpt-mermaid-_r_od_ .image-shape .label,#chatgpt-mermaid-_r_od_ .icon-shape .label{text-align:center;}#chatgpt-mermaid-_r_od_ .node.clickable{cursor:pointer;}#chatgpt-mermaid-_r_od_ .root .anchor path{fill:rgb(175, 175, 175)!important;stroke-width:0;stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_od_ .arrowheadPath{fill:rgb(175, 175, 175);}#chatgpt-mermaid-_r_od_ .edgePath .path{stroke:rgb(175, 175, 175);stroke-width:1px;}#chatgpt-mermaid-_r_od_ .flowchart-link{stroke:rgb(175, 175, 175);fill:none;}#chatgpt-mermaid-_r_od_ .edgeLabel{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-_r_od_ .edgeLabel p{background-color:rgb(0, 0, 0);}#chatgpt-mermaid-_r_od_ .edgeLabel rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_od_ .labelBkg{background-color:rgba(0, 0, 0, 0.5);}#chatgpt-mermaid-_r_od_ .cluster rect{fill:rgb(48, 48, 48);stroke:rgba(255, 255, 255, 0.15);stroke-width:1px;}#chatgpt-mermaid-_r_od_ .cluster text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_od_ .cluster span{color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_od_ div.mermaidTooltip{position:absolute;text-align:center;max-width:200px;padding:2px;font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:12px;background:rgb(48, 48, 48);border:1px solid rgba(255, 255, 255, 0.15);border-radius:2px;pointer-events:none;z-index:100;}#chatgpt-mermaid-_r_od_ .flowchartTitleText{text-anchor:middle;font-size:18px;fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_od_ rect.text{fill:none;stroke-width:0;}#chatgpt-mermaid-_r_od_ .icon-shape,#chatgpt-mermaid-_r_od_ .image-shape{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-_r_od_ .icon-shape p,#chatgpt-mermaid-_r_od_ .image-shape p{background-color:rgb(0, 0, 0);padding:2px;}#chatgpt-mermaid-_r_od_ .icon-shape .label rect,#chatgpt-mermaid-_r_od_ .image-shape .label rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_od_ .label-icon{display:inline-block;height:1em;overflow:visible;vertical-align:-0.125em;}#chatgpt-mermaid-_r_od_ .node .label-icon path{fill:currentColor;stroke:revert;stroke-width:revert;}#chatgpt-mermaid-_r_od_ .node .neo-node{stroke:rgb(31, 78, 148);}#chatgpt-mermaid-_r_od_ [data-look="neo"].node rect,#chatgpt-mermaid-_r_od_ [data-look="neo"].cluster rect,#chatgpt-mermaid-_r_od_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-_r_od_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_od_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-_r_od_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-_r_od_-gradient);stroke-width:1px;}#chatgpt-mermaid-_r_od_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_od_ [data-look="neo"].node .neo-line path{stroke:rgb(31, 78, 148);filter:none;}#chatgpt-mermaid-_r_od_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-_r_od_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_od_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-_r_od_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-_r_od_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_od_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-_r_od_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_od_ .node text{font-size:14px;font-weight:600;letter-spacing:normal;fill:rgb(153, 206, 255);}#chatgpt-mermaid-_r_od_ .edgeLabels text{font-size:13px;font-weight:600;letter-spacing:-0.08px;fill:rgb(153, 206, 255);}#chatgpt-mermaid-_r_od_ .node tspan[font-weight="normal"],#chatgpt-mermaid-_r_od_ .edgeLabels tspan[font-weight="normal"]{font-weight:600;}#chatgpt-mermaid-_r_od_ .edgeLabel .label rect{opacity:1;rx:13px;ry:13px;fill:rgb(0, 14, 26);stroke:rgb(26, 62, 95);stroke-width:1px;}#chatgpt-mermaid-_r_od_ .node rect,#chatgpt-mermaid-_r_od_ .node circle,#chatgpt-mermaid-_r_od_ .node ellipse,#chatgpt-mermaid-_r_od_ .node polygon,#chatgpt-mermaid-_r_od_ .node path{fill:rgb(0, 40, 77);stroke:rgba(255, 255, 255, 0.1);stroke-width:1px;}#chatgpt-mermaid-_r_od_ .node rect{rx:16px;ry:16px;}#chatgpt-mermaid-_r_od_ .mermaid-decision .label-container{fill:rgb(0, 14, 26);stroke:rgb(26, 62, 95);stroke-dasharray:2,2;}#chatgpt-mermaid-_r_od_ .edgePaths .flowchart-link{stroke:rgb(175, 175, 175);stroke-width:1px;stroke-linecap:round;stroke-linejoin:round;}#chatgpt-mermaid-_r_od_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_od_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}Student Adds MaterialPermission CheckDocument UnderstandingConcept ExtractionGlobal Concept MatchingDuplicate DetectionQuality AnalysisShare Permission?Keep Personal KnowledgeContribution CandidateVerificationApproved?Shared KnowledgeReturn for ReviewUpdate KnowledgeRelationshipsNoYesYesNo





Student contributions should improve the ecosystem without making private data public.
6. Document Intelligence and Knowledge Processing
Module ID: DOCINT

The platform must understand uploaded academic documents rather than treating them as simple text files.
6.1 Document ingestion
The ingestion pipeline shall support:
1. File validation.
2. Malware scanning.
3. Document type identification.
4. Text extraction.
5. OCR.
6. Layout analysis.
7. Table extraction.
8. Equation recognition.
9. Image and diagram recognition.
10. Academic classification.
11. Document summarization.
12. Semantic chunking.
13. Embedding generation.
14. Knowledge indexing.
6.2 AI-understandable document representation
This is an important requirement.

When a student uploads a 100-page PDF, the platform should produce more than a collection of embeddings.

It should create a structured representation of the document.

Example:

Document: Numerical_Methods_Lecture.pdf

DOCUMENT PROFILE
├── Subject: Numerical Methods
├── Language: English
├── Pages: 100
└── Document Type: Lecture Notes

STRUCTURED CONTENT
├── Chapter 1: Introduction
│   ├── Definition
│   ├── Theory
│   └── Examples
│
├── Chapter 2: Error Analysis
│   ├── Absolute Error
│   ├── Relative Error
│   └── Worked Examples
│
├── Chapter 3: Root Finding
│   ├── Bisection
│   ├── False Position
│   └── Newton-Raphson
│
└── Chapter 4: Interpolation
    ├── Lagrange
    ├── Newton
    ├── Formulas
    └── Solved Examples

DOCUMENT INTELLIGENCE
├── Important Definitions
├── Mathematical Formulas
├── Solution Procedures
├── Tables
├── Diagrams
├── Question Patterns
├── Cross References
└── Related Concepts



This structured representation should be stored as a separate document intelligence layer.

The original file must remain available for page-level citations and visual inspection.
6.3 Semantic document chunking
Documents shall be divided into meaningful units.

Chunking should preserve:
- Section hierarchy.
- Headings.
- Paragraph relationships.
- Equations.
- Formula explanations.
- Tables.
- Examples.
- Questions and answers.
- Page references.
A mathematical formula must not be separated from the explanation required to understand it.
6.4 Document intelligence updates
When a student adds a new document to an existing course, the system shall:
1. Analyze the new document.
2. Compare it with existing course materials.
3. Identify new concepts.
4. Identify repeated concepts.
5. Detect conflicting information.
6. Update course-topic associations.
7. Update searchable indexes.
8. Preserve source-specific information.
9. Notify relevant agents that the course context has changed.
6.5 Document quality requirements
The system should preserve:
- Original file.
- Extracted text.
- Structured document tree.
- Page-level references.
- Equations in machine-readable and display formats when possible.
- Extraction confidence.
- Processing version.
Low-confidence OCR must be clearly marked and should not silently become trusted knowledge.
7. Student Persona and Persistent Memory Engine
Module ID: MEMORY

This module is one of the most important parts of the entire application.

The platform should continuously maintain an evolving student persona.

The AI must understand the user beyond individual conversations.
7.1 Student persona
A Student Persona is a structured, evolving representation of the student's academic and learning characteristics.

It shall contain several categories.
Student Persona — Example
Student Profile

Illustrative persona

Evolving

Academic Identity
- Department: CSE
- Current semester: 4
- Academic interests: Programming, mathematics
- Active courses: 5
Learning Preferences
- Detailed step-by-step explanations.
- Formula-first mathematics.
- Examples after theoretical explanations.
- Prefers English terminology with Bengali clarification when needed.
Learning State
- Current focus: Numerical Methods.
- Active topic: Lagrange Interpolation.
- Previous topic: Newton-Raphson.
- Revision needed: Error Analysis.
Academic Behaviour
- Frequently asks follow-up questions.
- Prefers solving examples before attempting independent problems.
- Often requests faculty-style formatting.
Current Goals
- Complete assignment.
- Prepare for upcoming examination.
- Finish course revision.
All persona fields should have provenance, confidence and editable permissions. This example does not represent an actual student.

7.2 Memory categories
The memory system shall support the following types.
Memory type	Purpose
Identity Memory	Stable profile information
Academic Memory	Courses, departments, subjects
Preference Memory	Explanation and formatting preferences
Episodic Memory	Important past interactions
Semantic Memory	Learned facts and concepts
Progress Memory	Topic understanding and completion
Task Memory	Active assignments and projects
Behavioural Memory	Observed learning patterns
Context Memory	Current academic situation
Goal Memory	Student objectives and plans
7.3 Memory extraction during conversations
Requirement ID: MEM-001

The system shall analyze conversations for potentially useful memory updates.

Example:

Student:

"I don't understand when the teacher skips the intermediate calculations. Please show every calculation from now on."

The AI should:
1. Recognize an explicit learning preference.
2. Identify the relevant scope.
3. Update the student's preference memory.
4. Apply it to subsequent appropriate explanations.
5. Allow the student to inspect or modify the preference.
The system should not require the student to visit settings every time.
7.4 Memory updates during AI responses
Requirement ID: MEM-002

Memory updates should occur asynchronously during or after conversations.

The response generation pipeline should not need to wait for every background memory operation.

The architecture should support:
- Conversation event creation.
- Memory candidate extraction.
- Confidence evaluation.
- Duplicate detection.
- Memory consolidation.
- Memory update.
- Memory versioning.
For explicit instructions, the system should prioritize the requested update.

For inferred preferences, the system should use confidence thresholds and avoid turning one-time behaviour into permanent facts.
7.5 Memory provenance
Every important memory record shall contain:
- Memory category.
- Stored information.
- Source conversation or document.
- Creation timestamp.
- Last updated timestamp.
- Confidence score.
- Confirmation status.
- Expiration or review policy where applicable.
7.6 Memory correction
Students shall be able to say:
- "That is not my preferred method."
- "I already understand this topic."
- "I no longer study this course."
- "My faculty changed."
- "Don't use that explanation style."
The system must update the relevant memory and avoid continuing to rely on outdated information.
7.7 Memory consolidation
The system shall identify:
- Duplicate memories.
- Conflicting memories.
- Outdated information.
- Temporary information.
- Repeated preferences.
- Important academic developments.
Memory consolidation must preserve important historical context and not silently overwrite explicit student corrections.
7.8 Current academic state
The platform must maintain a continuously updated representation of where the student stands.

This state should include:
- Active courses.
- Active topics.
- Current assignment.
- Current project.
- Current study goals.
- Recently discussed concepts.
- Completed tasks.
- Pending tasks.
- Topics requiring revision.
- Recent knowledge gaps.
This state becomes a primary input to the AI Context Builder.
8. Autonomous AI Agent System
Module ID: AGENT

VibeStudyAI shall use an orchestrated collection of specialized agents rather than one unrestricted autonomous agent.

The agents should independently maintain the student's academic environment while respecting access permissions and action boundaries.
8.1 Agent architecture
Central AI Orchestrator

Routes tasks, manages context and delegates work.

Persona Agent

Maintains student profile.


Memory Agent

Extracts and updates memory.


Knowledge Agent

Organizes academic knowledge.


Course Agent

Maintains course structures.


Planning Agent

Organizes academic tasks.


Research Agent

Research and source analysis.


Verification Agent

Checks calculations and claims.


Progress Agent

Tracks learning progress.




8.2 Agent responsibilities
Agent	Responsibilities
Orchestrator	Intent classification, routing and task coordination
Persona Agent	Updates structured student persona
Memory Agent	Extracts, consolidates and retrieves memories
Course Agent	Organizes courses and topics
Document Agent	Processes uploaded materials
Knowledge Agent	Maps concepts and connects knowledge
Retrieval Agent	Finds relevant academic records
Teaching Style Agent	Identifies and applies explanation preferences
Planning Agent	Creates and updates study plans
Assignment Agent	Manages assignment workflows
Research Agent	Researches and organizes academic sources
Math Agent	Handles mathematical problems
Coding Agent	Helps with programming and debugging
Verification Agent	Checks answers and source consistency
Progress Agent	Tracks topic understanding and completion
8.3 Autonomous operations
The agents should be able to perform routine operations without requiring repeated student instructions.

Examples:
- Automatically classify an uploaded document.
- Identify the course to which it belongs.
- Suggest new topics.
- Connect a topic to an existing global concept.
- Update document indexes.
- Extract a new learning preference.
- Summarize a long conversation.
- Update task status after student confirmation.
- Detect unfinished assignments.
- Identify knowledge gaps.
- Recommend relevant revision materials.
- Find similar academic questions.
- Organize generated documents.
- Detect outdated course information.
8.4 Agent autonomy levels
Level	Behaviour
Level 0	Read-only analysis
Level 1	Suggests changes
Level 2	Performs reversible personal updates
Level 3	Executes approved multi-step tasks
Level 4	Runs scheduled autonomous workflows within granted permissions
Examples:
- Adding an explicitly requested preference: Level 2.
- Creating a suggested revision plan: Level 1.
- Reorganizing a student's course files: Level 2, with undo support.
- Sending a document to another person: requires explicit approval.
- Publishing personal materials to shared knowledge: requires explicit sharing permission and verification.
The platform shall never allow an agent to bypass privacy restrictions simply because a task is described as autonomous.
8.5 Agent event system
Agents shall respond to events rather than constantly scanning the entire database.

Example events:
- conversation.message.created
- conversation.completed
- memory.candidate.created
- document.uploaded
- document.processed
- course.created
- topic.created
- topic.updated
- assignment.created
- assignment.completed
- student.preference.updated
- knowledge.contribution.submitted
This enables efficient background processing and reliable task orchestration.
8.6 Agent observability
Students should be able to see important background actions.

Example activity feed:
AI Activity
- Course context updated
  
  Numerical Methods · Added new lecture material.
- Learning preference identified
  
  Step-by-step explanations preferred for mathematics.
- Knowledge connected
  
  Lagrange Interpolation linked to global concept registry.
- Study task updated
  
  Previous practice session marked as completed after confirmation.

Students must be able to inspect, correct and undo eligible agent actions.
9. Academic Execution Engine
Module ID: EXECUTION

The platform must provide an integrated environment for completing and understanding academic tasks.

This module shall use the student's course materials, academic memory, relevant knowledge records and active conversation context.
9.1 General academic task workflow
The AI shall follow a common workflow:
1. Understand the student's request.
2. Identify the academic objective.
3. Determine the relevant course.
4. Identify the topic.
5. Retrieve relevant academic material.
6. Retrieve similar questions and examples.
7. Identify applicable teaching preferences.
8. Build a task-specific context.
9. Select the appropriate AI model and tools.
10. Generate the answer or artifact.
11. Verify important claims and calculations.
12. Present the result with references.
13. Update relevant student memory and task state.
Not every operation requires every step. Simple questions should not incur the cost of a complex multi-agent workflow.
9.2 Assignment Assistant
Requirement ID: EXEC-001

The system shall support complete assignment workflows.
rorapandeisgn.com


Supported operations:
- Assignment creation.
- Assignment document upload.
- Question extraction.
- Requirement analysis.
- Course identification.
- Topic identification.
- Research and reference retrieval.
- Solution planning.
- Question-by-question assistance.
- Answer review.
- Mathematical verification.
- Writing improvement.
- Formatting.
- Document generation.
- Progress tracking.
Assignment structure
An assignment shall contain:
Field	Description
Title	Assignment name
Course	Associated course
Topics	Related course topics
Instructions	Original requirements
Questions	Individual questions
Deadline	Optional due date
Status	Current progress
Materials	Supporting documents
Drafts	Student and AI-assisted drafts
References	Sources used
Final document	Exported artifact
Assignment question handling
The system must support individual question workflows.

For example:

A student uploads an assignment containing ten questions.

The AI should:
1. Extract and organize all ten questions.
2. Preserve the original question numbering.
3. Identify relevant topics for each question.
4. Retrieve appropriate course materials.
5. Establish a shared assignment context.
6. Allow the student to work on Question 1.
7. Retain relevant assignment context when moving to Question 2.
8. Recognize completed questions.
9. Identify dependencies between questions.
10. Track the overall assignment.
The student should not need to upload the same assignment again for every question.
Cross-question context
This is an essential requirement.

If Question 2 depends on a definition, formula or assumption established in Question 1, the system should retain that relationship.

However, it must not incorrectly carry over an assumption from an unrelated question.

The context builder must distinguish:
- Entire assignment context.
- Individual question context.
- Shared definitions.
- Previous solution results.
- Student corrections.
- Unresolved questions.
Assignment deliverables
The platform shall support:
- Structured answers.
- Mathematical solutions.
- Tables.
- Diagrams.
- Reports.
- References.
- Bibliographies.
- DOCX.
- PDF.
The AI should help students understand and produce their work, disclose the use of external sources and avoid fabricating references.
9.3 Report Writing Engine
Requirement ID: EXEC-002

The system shall assist with structured academic reports.

The report engine should understand:
- Report requirements.
- Academic subject.
- Required structure.
- Referencing format.
- Source documents.
- Course-specific instructions.
- Word limits.
- Formatting requirements.
Supported sections may include:
- Title page.
- Abstract.
- Introduction.
- Objectives.
- Literature review.
- Methodology.
- Analysis.
- Results.
- Discussion.
- Conclusion.
- References.
- Appendices.
The system shall maintain source provenance and distinguish student-written content from AI-generated drafts.
9.4 Mathematical Problem Solver
Requirement ID: EXEC-003

The platform shall support mathematical problem-solving.

Supported capabilities:
- Algebra.
- Calculus.
- Linear algebra.
- Numerical methods.
- Statistics.
- Probability.
- Discrete mathematics.
- Differential equations.
- Engineering mathematics.
Mathematical execution pipeline
#chatgpt-mermaid-_r_pn_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(237, 237, 237);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-_r_pn_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_pn_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_pn_ .error-icon{fill:rgb(48, 48, 48);}#chatgpt-mermaid-_r_pn_ .error-text{fill:rgb(237, 237, 237);stroke:rgb(237, 237, 237);}#chatgpt-mermaid-_r_pn_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-_r_pn_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-_r_pn_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-_r_pn_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-_r_pn_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-_r_pn_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-_r_pn_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_pn_ .marker.cross{stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_pn_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-_r_pn_ p{margin:0;}#chatgpt-mermaid-_r_pn_ .label{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_pn_ .cluster-label text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_pn_ .cluster-label span{color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_pn_ .cluster-label span p{background-color:transparent;}#chatgpt-mermaid-_r_pn_ .label text,#chatgpt-mermaid-_r_pn_ span{fill:rgb(237, 237, 237);color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_pn_ .node rect,#chatgpt-mermaid-_r_pn_ .node circle,#chatgpt-mermaid-_r_pn_ .node ellipse,#chatgpt-mermaid-_r_pn_ .node polygon,#chatgpt-mermaid-_r_pn_ .node path{fill:rgb(9, 23, 44);stroke:rgb(31, 78, 148);stroke-width:1px;}#chatgpt-mermaid-_r_pn_ .rough-node .label text,#chatgpt-mermaid-_r_pn_ .node .label text,#chatgpt-mermaid-_r_pn_ .image-shape .label,#chatgpt-mermaid-_r_pn_ .icon-shape .label{text-anchor:middle;}#chatgpt-mermaid-_r_pn_ .node .katex path{fill:#000;stroke:#000;stroke-width:1px;}#chatgpt-mermaid-_r_pn_ .rough-node .label,#chatgpt-mermaid-_r_pn_ .node .label,#chatgpt-mermaid-_r_pn_ .image-shape .label,#chatgpt-mermaid-_r_pn_ .icon-shape .label{text-align:center;}#chatgpt-mermaid-_r_pn_ .node.clickable{cursor:pointer;}#chatgpt-mermaid-_r_pn_ .root .anchor path{fill:rgb(175, 175, 175)!important;stroke-width:0;stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_pn_ .arrowheadPath{fill:rgb(175, 175, 175);}#chatgpt-mermaid-_r_pn_ .edgePath .path{stroke:rgb(175, 175, 175);stroke-width:1px;}#chatgpt-mermaid-_r_pn_ .flowchart-link{stroke:rgb(175, 175, 175);fill:none;}#chatgpt-mermaid-_r_pn_ .edgeLabel{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-_r_pn_ .edgeLabel p{background-color:rgb(0, 0, 0);}#chatgpt-mermaid-_r_pn_ .edgeLabel rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_pn_ .labelBkg{background-color:rgba(0, 0, 0, 0.5);}#chatgpt-mermaid-_r_pn_ .cluster rect{fill:rgb(48, 48, 48);stroke:rgba(255, 255, 255, 0.15);stroke-width:1px;}#chatgpt-mermaid-_r_pn_ .cluster text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_pn_ .cluster span{color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_pn_ div.mermaidTooltip{position:absolute;text-align:center;max-width:200px;padding:2px;font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:12px;background:rgb(48, 48, 48);border:1px solid rgba(255, 255, 255, 0.15);border-radius:2px;pointer-events:none;z-index:100;}#chatgpt-mermaid-_r_pn_ .flowchartTitleText{text-anchor:middle;font-size:18px;fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_pn_ rect.text{fill:none;stroke-width:0;}#chatgpt-mermaid-_r_pn_ .icon-shape,#chatgpt-mermaid-_r_pn_ .image-shape{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-_r_pn_ .icon-shape p,#chatgpt-mermaid-_r_pn_ .image-shape p{background-color:rgb(0, 0, 0);padding:2px;}#chatgpt-mermaid-_r_pn_ .icon-shape .label rect,#chatgpt-mermaid-_r_pn_ .image-shape .label rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_pn_ .label-icon{display:inline-block;height:1em;overflow:visible;vertical-align:-0.125em;}#chatgpt-mermaid-_r_pn_ .node .label-icon path{fill:currentColor;stroke:revert;stroke-width:revert;}#chatgpt-mermaid-_r_pn_ .node .neo-node{stroke:rgb(31, 78, 148);}#chatgpt-mermaid-_r_pn_ [data-look="neo"].node rect,#chatgpt-mermaid-_r_pn_ [data-look="neo"].cluster rect,#chatgpt-mermaid-_r_pn_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-_r_pn_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_pn_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-_r_pn_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-_r_pn_-gradient);stroke-width:1px;}#chatgpt-mermaid-_r_pn_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_pn_ [data-look="neo"].node .neo-line path{stroke:rgb(31, 78, 148);filter:none;}#chatgpt-mermaid-_r_pn_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-_r_pn_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_pn_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-_r_pn_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-_r_pn_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_pn_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-_r_pn_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_pn_ .node text{font-size:14px;font-weight:600;letter-spacing:normal;fill:rgb(153, 206, 255);}#chatgpt-mermaid-_r_pn_ .edgeLabels text{font-size:13px;font-weight:600;letter-spacing:-0.08px;fill:rgb(153, 206, 255);}#chatgpt-mermaid-_r_pn_ .node tspan[font-weight="normal"],#chatgpt-mermaid-_r_pn_ .edgeLabels tspan[font-weight="normal"]{font-weight:600;}#chatgpt-mermaid-_r_pn_ .edgeLabel .label rect{opacity:1;rx:13px;ry:13px;fill:rgb(0, 14, 26);stroke:rgb(26, 62, 95);stroke-width:1px;}#chatgpt-mermaid-_r_pn_ .node rect,#chatgpt-mermaid-_r_pn_ .node circle,#chatgpt-mermaid-_r_pn_ .node ellipse,#chatgpt-mermaid-_r_pn_ .node polygon,#chatgpt-mermaid-_r_pn_ .node path{fill:rgb(0, 40, 77);stroke:rgba(255, 255, 255, 0.1);stroke-width:1px;}#chatgpt-mermaid-_r_pn_ .node rect{rx:16px;ry:16px;}#chatgpt-mermaid-_r_pn_ .mermaid-decision .label-container{fill:rgb(0, 14, 26);stroke:rgb(26, 62, 95);stroke-dasharray:2,2;}#chatgpt-mermaid-_r_pn_ .edgePaths .flowchart-link{stroke:rgb(175, 175, 175);stroke-width:1px;stroke-linecap:round;stroke-linejoin:round;}#chatgpt-mermaid-_r_pn_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_pn_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}Question InputOCR / Equation RecognitionProblem UnderstandingCourse and Method RetrievalFaculty Style ContextSymbolic / Numerical SolverStep GenerationIndependent VerificationVerified?Format SolutionRe-evaluateAnswer with ReferencesYesNo





The system should support:
- Formula rendering.
- Step-by-step calculations.
- Intermediate results.
- Tables.
- Graphs.
- Mathematical notation.
- Multiple solution methods.
- Error estimation.
- Numerical verification.
For every problem, the AI should prioritize the method requested by the student or required by the available course material.
9.5 Programming Assistant
Requirement ID: EXEC-004

The system shall assist students with programming-related academic tasks.

Features:
- Code explanation.
- Debugging.
- Algorithm explanation.
- Complexity analysis.
- Programming assignments.
- Database design.
- SQL queries.
- Code review.
- Flowcharts.
- UML diagrams.
- Pseudocode.
- Test case generation.
The platform should support code execution only inside appropriately isolated environments with resource and security limits.
9.6 Exam Preparation Engine
Requirement ID: EXEC-005

The platform shall generate personalized examination preparation experiences.

Features:
- Course syllabus analysis.
- Topic prioritization.
- Previous question analysis.
- Practice question generation.
- Topic-based quizzes.
- Mock examination.
- Revision schedules.
- Knowledge gap analysis.
- Progress tracking.
Question frequency in historical examination data may inform practice prioritization but must not be presented as a guarantee of future examination content.
9.7 Research Assistant
Requirement ID: EXEC-006

The platform shall help students conduct academic research.

Features:
- Topic exploration.
- Research question generation.
- Literature discovery.
- Paper summarization.
- Source comparison.
- Research gap exploration.
- Methodology planning.
- Reference organization.
- Citation assistance.
Where external research is required, the platform must distinguish retrieved publications from generated interpretations.
9.8 Project Workspace
Requirement ID: EXEC-007

Students shall be able to create long-running academic projects.

A project may contain:
- Project description.
- Objectives.
- Requirements.
- Tasks.
- Milestones.
- Source materials.
- Technical documents.
- Code files.
- Diagrams.
- Reports.
- Project conversations.
- Decisions and progress history.
The project must maintain its own persistent context, while still being able to retrieve relevant student and course knowledge.
10. AI Orchestration and Context Engineering
Module ID: AIENGINE

This module determines what the AI should know before generating a response.

It is the central intelligence layer connecting chat, memory, knowledge and agents.
10.1 AI orchestrator
The AI Orchestrator shall:
- Receive student messages.
- Identify intent.
- Identify task complexity.
- Resolve course context.
- Retrieve memory.
- Retrieve academic knowledge.
- Select specialized tools.
- Select an appropriate model.
- Assemble context.
- Execute the task.
- Verify the result.
- Stream the response.
- Trigger background updates.
10.2 Context hierarchy
The AI should not load every student document or every conversation into every request.

Instead, it should build a dynamic context based on relevance.

Recommended hierarchy:
Context priority	Context source
1	Current user message
2	Current conversation
3	Active assignment or project
4	Active course and topic
5	Relevant faculty teaching profile
6	Student learning preferences
7	Relevant academic knowledge
8	Relevant long-term memory
9	General knowledge
This hierarchy is a retrieval priority, not an absolute instruction hierarchy. Explicit task requirements and trusted source authority must still be respected.
10.3 Context Builder
The Context Builder shall assemble a structured context package.

Example:

{
  "student_context": {
    "level": "intermediate",
    "preferred_language": "English",
    "explanation_style": "detailed"
  },
  "academic_context": {
    "course": "Numerical Methods",
    "topic": "Lagrange Interpolation",
    "course_id": "COURSE_001"
  },
  "teaching_context": {
    "method": "faculty_example_based",
    "notation": "lecture_notation",
    "show_intermediate_steps": true
  },
  "conversation_context": {
    "active_task": "assignment_001",
    "current_question": 2,
    "previous_question_status": "completed"
  },
  "retrieved_knowledge": [
    {
      "source": "Lecture 04",
      "page": 12,
      "relevance": 0.94
    }
  ],
  "response_requirements": {
    "show_formula": true,
    "include_steps": true,
    "include_sources": true
  }
}



The actual system must enforce authorization before adding any retrieved material to this context.
10.4 Model routing
The system should support multiple AI providers.

Model selection shall consider:
- Task complexity.
- Mathematical reasoning requirements.
- Vision requirements.
- Context length.
- Response latency.
- Availability.
- Cost.
- User subscription.
- Credit balance.
Example routing:
Request	Preferred processing
Simple concept question	Low-cost text model
Complex derivation	Advanced reasoning model + math tools
Handwritten question	Vision model + verification
Large PDF	Document processing + retrieval + text model
Programming task	Coding-capable model
Report generation	Long-context writing model
Knowledge extraction	Structured extraction model
The system shall support fallback providers when a model becomes unavailable.
10.5 Answer verification
The platform shall use verification mechanisms according to task type.

Examples:
- Mathematical results: symbolic or numerical verification.
- Programming: isolated tests where possible.
- Academic explanations: source consistency checks.
- Citations: confirm source existence and page references.
- Document summaries: compare extracted claims against source material.
A verification failure should trigger correction, an uncertainty warning or a request for clarification.
10.6 Context optimization
To control cost and latency, the system should support:
- Conversation summarization.
- Relevant memory retrieval.
- Selective document retrieval.
- Semantic caching.
- Context deduplication.
- Token budgeting.
- Model routing.
- Background indexing.
- Reusable document summaries.
The platform should not repeatedly send an entire 100-page document to an LLM when only two pages are relevant.
11. End-to-end system workflows
The following workflows define how the modules work together.
11.1 First-time student onboarding
#chatgpt-mermaid-_r_q3_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(237, 237, 237);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-_r_q3_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_q3_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_q3_ .error-icon{fill:rgb(48, 48, 48);}#chatgpt-mermaid-_r_q3_ .error-text{fill:rgb(237, 237, 237);stroke:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q3_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-_r_q3_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-_r_q3_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-_r_q3_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-_r_q3_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-_r_q3_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-_r_q3_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_q3_ .marker.cross{stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_q3_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-_r_q3_ p{margin:0;}#chatgpt-mermaid-_r_q3_ .label{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q3_ .cluster-label text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q3_ .cluster-label span{color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q3_ .cluster-label span p{background-color:transparent;}#chatgpt-mermaid-_r_q3_ .label text,#chatgpt-mermaid-_r_q3_ span{fill:rgb(237, 237, 237);color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q3_ .node rect,#chatgpt-mermaid-_r_q3_ .node circle,#chatgpt-mermaid-_r_q3_ .node ellipse,#chatgpt-mermaid-_r_q3_ .node polygon,#chatgpt-mermaid-_r_q3_ .node path{fill:rgb(9, 23, 44);stroke:rgb(31, 78, 148);stroke-width:1px;}#chatgpt-mermaid-_r_q3_ .rough-node .label text,#chatgpt-mermaid-_r_q3_ .node .label text,#chatgpt-mermaid-_r_q3_ .image-shape .label,#chatgpt-mermaid-_r_q3_ .icon-shape .label{text-anchor:middle;}#chatgpt-mermaid-_r_q3_ .node .katex path{fill:#000;stroke:#000;stroke-width:1px;}#chatgpt-mermaid-_r_q3_ .rough-node .label,#chatgpt-mermaid-_r_q3_ .node .label,#chatgpt-mermaid-_r_q3_ .image-shape .label,#chatgpt-mermaid-_r_q3_ .icon-shape .label{text-align:center;}#chatgpt-mermaid-_r_q3_ .node.clickable{cursor:pointer;}#chatgpt-mermaid-_r_q3_ .root .anchor path{fill:rgb(175, 175, 175)!important;stroke-width:0;stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_q3_ .arrowheadPath{fill:rgb(175, 175, 175);}#chatgpt-mermaid-_r_q3_ .edgePath .path{stroke:rgb(175, 175, 175);stroke-width:1px;}#chatgpt-mermaid-_r_q3_ .flowchart-link{stroke:rgb(175, 175, 175);fill:none;}#chatgpt-mermaid-_r_q3_ .edgeLabel{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-_r_q3_ .edgeLabel p{background-color:rgb(0, 0, 0);}#chatgpt-mermaid-_r_q3_ .edgeLabel rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_q3_ .labelBkg{background-color:rgba(0, 0, 0, 0.5);}#chatgpt-mermaid-_r_q3_ .cluster rect{fill:rgb(48, 48, 48);stroke:rgba(255, 255, 255, 0.15);stroke-width:1px;}#chatgpt-mermaid-_r_q3_ .cluster text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q3_ .cluster span{color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q3_ div.mermaidTooltip{position:absolute;text-align:center;max-width:200px;padding:2px;font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:12px;background:rgb(48, 48, 48);border:1px solid rgba(255, 255, 255, 0.15);border-radius:2px;pointer-events:none;z-index:100;}#chatgpt-mermaid-_r_q3_ .flowchartTitleText{text-anchor:middle;font-size:18px;fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q3_ rect.text{fill:none;stroke-width:0;}#chatgpt-mermaid-_r_q3_ .icon-shape,#chatgpt-mermaid-_r_q3_ .image-shape{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-_r_q3_ .icon-shape p,#chatgpt-mermaid-_r_q3_ .image-shape p{background-color:rgb(0, 0, 0);padding:2px;}#chatgpt-mermaid-_r_q3_ .icon-shape .label rect,#chatgpt-mermaid-_r_q3_ .image-shape .label rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_q3_ .label-icon{display:inline-block;height:1em;overflow:visible;vertical-align:-0.125em;}#chatgpt-mermaid-_r_q3_ .node .label-icon path{fill:currentColor;stroke:revert;stroke-width:revert;}#chatgpt-mermaid-_r_q3_ .node .neo-node{stroke:rgb(31, 78, 148);}#chatgpt-mermaid-_r_q3_ [data-look="neo"].node rect,#chatgpt-mermaid-_r_q3_ [data-look="neo"].cluster rect,#chatgpt-mermaid-_r_q3_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-_r_q3_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_q3_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-_r_q3_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-_r_q3_-gradient);stroke-width:1px;}#chatgpt-mermaid-_r_q3_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_q3_ [data-look="neo"].node .neo-line path{stroke:rgb(31, 78, 148);filter:none;}#chatgpt-mermaid-_r_q3_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-_r_q3_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_q3_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-_r_q3_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-_r_q3_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_q3_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-_r_q3_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_q3_ .node text{font-size:14px;font-weight:600;letter-spacing:normal;fill:rgb(153, 206, 255);}#chatgpt-mermaid-_r_q3_ .edgeLabels text{font-size:13px;font-weight:600;letter-spacing:-0.08px;fill:rgb(153, 206, 255);}#chatgpt-mermaid-_r_q3_ .node tspan[font-weight="normal"],#chatgpt-mermaid-_r_q3_ .edgeLabels tspan[font-weight="normal"]{font-weight:600;}#chatgpt-mermaid-_r_q3_ .edgeLabel .label rect{opacity:1;rx:13px;ry:13px;fill:rgb(0, 14, 26);stroke:rgb(26, 62, 95);stroke-width:1px;}#chatgpt-mermaid-_r_q3_ .node rect,#chatgpt-mermaid-_r_q3_ .node circle,#chatgpt-mermaid-_r_q3_ .node ellipse,#chatgpt-mermaid-_r_q3_ .node polygon,#chatgpt-mermaid-_r_q3_ .node path{fill:rgb(0, 40, 77);stroke:rgba(255, 255, 255, 0.1);stroke-width:1px;}#chatgpt-mermaid-_r_q3_ .node rect{rx:16px;ry:16px;}#chatgpt-mermaid-_r_q3_ .mermaid-decision .label-container{fill:rgb(0, 14, 26);stroke:rgb(26, 62, 95);stroke-dasharray:2,2;}#chatgpt-mermaid-_r_q3_ .edgePaths .flowchart-link{stroke:rgb(175, 175, 175);stroke-width:1px;stroke-linecap:round;stroke-linejoin:round;}#chatgpt-mermaid-_r_q3_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_q3_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}Open VibeStudyAICreate AccountOptional Academic ProfileCreate First CourseAdd Course TopicsUpload MaterialsDocument ProcessingAcademic Context CreatedStudent Starts ChatAI Uses Academic ContextMemory Begins Developing





Students must be able to skip onboarding questions and start chatting immediately.
11.2 Asking an academic question
Example:

Student asks:

"Explain Lagrange Interpolation using my course method."

System process:
1. Detect mathematical explanation intent.
2. Identify the active course.
3. Resolve the course topic.
4. Retrieve relevant lecture notes.
5. Search similar solved questions.
6. Identify available teaching-style information.
7. Retrieve relevant student preferences.
8. Build the answer context.
9. Generate an explanation.
10. Verify mathematical statements.
11. Provide source references.
12. Update the conversation context.
11.3 Uploading a new lecture
1. Student uploads a PDF.
2. Document Agent validates the file.
3. Document Agent extracts its content.
4. OCR and layout processing identify structured content.
5. The AI identifies subject and course.
6. Course Agent proposes the correct placement.
7. Knowledge Agent extracts topics and concepts.
8. Global Concept Registry is searched.
9. New concepts are proposed where needed.
10. Embeddings and indexes are updated.
11. Memory Agent identifies relevant student information.
12. The student receives a processing summary.
11.4 Continuing a multi-question assignment
#chatgpt-mermaid-_r_q4_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(237, 237, 237);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-_r_q4_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_q4_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_q4_ .error-icon{fill:rgb(48, 48, 48);}#chatgpt-mermaid-_r_q4_ .error-text{fill:rgb(237, 237, 237);stroke:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q4_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-_r_q4_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-_r_q4_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-_r_q4_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-_r_q4_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-_r_q4_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-_r_q4_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_q4_ .marker.cross{stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_q4_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-_r_q4_ p{margin:0;}#chatgpt-mermaid-_r_q4_ .label{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q4_ .cluster-label text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q4_ .cluster-label span{color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q4_ .cluster-label span p{background-color:transparent;}#chatgpt-mermaid-_r_q4_ .label text,#chatgpt-mermaid-_r_q4_ span{fill:rgb(237, 237, 237);color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q4_ .node rect,#chatgpt-mermaid-_r_q4_ .node circle,#chatgpt-mermaid-_r_q4_ .node ellipse,#chatgpt-mermaid-_r_q4_ .node polygon,#chatgpt-mermaid-_r_q4_ .node path{fill:rgb(9, 23, 44);stroke:rgb(31, 78, 148);stroke-width:1px;}#chatgpt-mermaid-_r_q4_ .rough-node .label text,#chatgpt-mermaid-_r_q4_ .node .label text,#chatgpt-mermaid-_r_q4_ .image-shape .label,#chatgpt-mermaid-_r_q4_ .icon-shape .label{text-anchor:middle;}#chatgpt-mermaid-_r_q4_ .node .katex path{fill:#000;stroke:#000;stroke-width:1px;}#chatgpt-mermaid-_r_q4_ .rough-node .label,#chatgpt-mermaid-_r_q4_ .node .label,#chatgpt-mermaid-_r_q4_ .image-shape .label,#chatgpt-mermaid-_r_q4_ .icon-shape .label{text-align:center;}#chatgpt-mermaid-_r_q4_ .node.clickable{cursor:pointer;}#chatgpt-mermaid-_r_q4_ .root .anchor path{fill:rgb(175, 175, 175)!important;stroke-width:0;stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_q4_ .arrowheadPath{fill:rgb(175, 175, 175);}#chatgpt-mermaid-_r_q4_ .edgePath .path{stroke:rgb(175, 175, 175);stroke-width:1px;}#chatgpt-mermaid-_r_q4_ .flowchart-link{stroke:rgb(175, 175, 175);fill:none;}#chatgpt-mermaid-_r_q4_ .edgeLabel{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-_r_q4_ .edgeLabel p{background-color:rgb(0, 0, 0);}#chatgpt-mermaid-_r_q4_ .edgeLabel rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_q4_ .labelBkg{background-color:rgba(0, 0, 0, 0.5);}#chatgpt-mermaid-_r_q4_ .cluster rect{fill:rgb(48, 48, 48);stroke:rgba(255, 255, 255, 0.15);stroke-width:1px;}#chatgpt-mermaid-_r_q4_ .cluster text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q4_ .cluster span{color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q4_ div.mermaidTooltip{position:absolute;text-align:center;max-width:200px;padding:2px;font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:12px;background:rgb(48, 48, 48);border:1px solid rgba(255, 255, 255, 0.15);border-radius:2px;pointer-events:none;z-index:100;}#chatgpt-mermaid-_r_q4_ .flowchartTitleText{text-anchor:middle;font-size:18px;fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_q4_ rect.text{fill:none;stroke-width:0;}#chatgpt-mermaid-_r_q4_ .icon-shape,#chatgpt-mermaid-_r_q4_ .image-shape{background-color:rgb(0, 0, 0);text-align:center;}#chatgpt-mermaid-_r_q4_ .icon-shape p,#chatgpt-mermaid-_r_q4_ .image-shape p{background-color:rgb(0, 0, 0);padding:2px;}#chatgpt-mermaid-_r_q4_ .icon-shape .label rect,#chatgpt-mermaid-_r_q4_ .image-shape .label rect{opacity:0.5;background-color:rgb(0, 0, 0);fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_q4_ .label-icon{display:inline-block;height:1em;overflow:visible;vertical-align:-0.125em;}#chatgpt-mermaid-_r_q4_ .node .label-icon path{fill:currentColor;stroke:revert;stroke-width:revert;}#chatgpt-mermaid-_r_q4_ .node .neo-node{stroke:rgb(31, 78, 148);}#chatgpt-mermaid-_r_q4_ [data-look="neo"].node rect,#chatgpt-mermaid-_r_q4_ [data-look="neo"].cluster rect,#chatgpt-mermaid-_r_q4_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-_r_q4_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_q4_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-_r_q4_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-_r_q4_-gradient);stroke-width:1px;}#chatgpt-mermaid-_r_q4_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_q4_ [data-look="neo"].node .neo-line path{stroke:rgb(31, 78, 148);filter:none;}#chatgpt-mermaid-_r_q4_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-_r_q4_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_q4_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-_r_q4_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-_r_q4_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_q4_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-_r_q4_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_q4_ .node text{font-size:14px;font-weight:600;letter-spacing:normal;fill:rgb(153, 206, 255);}#chatgpt-mermaid-_r_q4_ .edgeLabels text{font-size:13px;font-weight:600;letter-spacing:-0.08px;fill:rgb(153, 206, 255);}#chatgpt-mermaid-_r_q4_ .node tspan[font-weight="normal"],#chatgpt-mermaid-_r_q4_ .edgeLabels tspan[font-weight="normal"]{font-weight:600;}#chatgpt-mermaid-_r_q4_ .edgeLabel .label rect{opacity:1;rx:13px;ry:13px;fill:rgb(0, 14, 26);stroke:rgb(26, 62, 95);stroke-width:1px;}#chatgpt-mermaid-_r_q4_ .node rect,#chatgpt-mermaid-_r_q4_ .node circle,#chatgpt-mermaid-_r_q4_ .node ellipse,#chatgpt-mermaid-_r_q4_ .node polygon,#chatgpt-mermaid-_r_q4_ .node path{fill:rgb(0, 40, 77);stroke:rgba(255, 255, 255, 0.1);stroke-width:1px;}#chatgpt-mermaid-_r_q4_ .node rect{rx:16px;ry:16px;}#chatgpt-mermaid-_r_q4_ .mermaid-decision .label-container{fill:rgb(0, 14, 26);stroke:rgb(26, 62, 95);stroke-dasharray:2,2;}#chatgpt-mermaid-_r_q4_ .edgePaths .flowchart-link{stroke:rgb(175, 175, 175);stroke-width:1px;stroke-linecap:round;stroke-linejoin:round;}#chatgpt-mermaid-_r_q4_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_q4_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}Upload AssignmentExtract All QuestionsMap Questions to TopicsBuild Assignment ContextStudent Opens Question 1Retrieve Related MaterialsGenerate Guided SolutionVerify and SaveQuestion 1 CompletedStudent Opens Question 2Restore Shared AssignmentContextRetrieve Question 2 SpecificMaterialsGenerate Next SolutionUpdate Assignment Progress





The system must preserve previous decisions and student corrections while isolating the context of unrelated questions.
11.5 Continuous memory updates
1. A message is created.
2. Conversation context is updated.
3. Memory Agent receives an event.
4. The agent identifies candidate memories.
5. Candidates are categorized.
6. Duplicate and conflict checks run.
7. Explicit facts are stored according to user instructions.
8. Inferred information is assigned confidence.
9. Student persona is updated when appropriate.
10. The context index is refreshed.
11.6 Autonomous academic planning
When authorized, the Planning Agent shall:
1. Inspect active courses.
2. Inspect pending assignments.
3. Review upcoming deadlines supplied by the student.
4. Identify unfinished topics.
5. Review student goals.
6. Estimate task requirements.
7. Generate a study schedule.
8. Present the schedule.
9. Track confirmed tasks.
10. Update progress based on subsequent activity.
The system shall not invent deadlines or assume that a student has completed an activity merely because the AI discussed it.
12. Application Interface Requirements
Module ID: UI
12.1 Main navigation
The desktop application should have a persistent sidebar.
sikho.ai


Recommended navigation:
- New Chat.
- Search.
- Recent Conversations.
- My Courses.
- Assignments.
- Projects.
- Study Planner.
- Knowledge Library.
- Academic Profile.
- AI Activity.
- Settings.
12.2 Main chat interface
The central chat should support:
- Conversation title.
- Active context.
- Message history.
- Markdown.
- Mathematical LaTeX.
- Tables.
- Code blocks.
- Images.
- File attachments.
- Source citations.
- Streaming.
- Regeneration.
- Message feedback.
12.3 Course interface
x-kaizen.com


A course page shall have:
- Overview.
- Course structure.
- Topics.
- Materials.
- Assignments.
- Related conversations.
- AI knowledge.
- Course activity.
12.4 Knowledge interface
Students should be able to inspect the information the system has organized.

It should include:
- My documents.
- Extracted document summaries.
- Course knowledge.
- Topic relationships.
- Saved questions.
- Personal notes.
- AI-generated learning resources.
12.5 Student intelligence interface
devpost.com


The student shall be able to inspect:
- Academic profile.
- Learning preferences.
- Current academic state.
- Memory records.
- Active goals.
- Knowledge gaps.
- Study progress.
- Agent activity.
Students must be able to edit or correct memory.
12.6 Responsive design
The system shall support:
- Desktop browsers.
- Tablets.
- Mobile browsers.
- PWA installation.
- Touch-friendly interactions.
The mobile experience shall prioritize chat, camera uploads, course navigation and access to saved materials.
13. Data Architecture and Database Requirements
Module ID: DATA
13.1 Database strategy
The initial platform shall use PostgreSQL as its primary relational database.

Recommended supporting technologies:
- pgvector for semantic embeddings.
- PostgreSQL full-text search for keyword retrieval.
- Redis for caching and queues.
- Object storage for uploaded documents.
- Background workers for document and AI processing.
A dedicated graph database is not required for the initial release. Knowledge relationships can initially be represented using relational tables and indexed graph edges.
13.2 Core entity relationships
#chatgpt-mermaid-_r_qq_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(237, 237, 237);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-_r_qq_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_qq_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-_r_qq_ .error-icon{fill:rgb(48, 48, 48);}#chatgpt-mermaid-_r_qq_ .error-text{fill:rgb(237, 237, 237);stroke:rgb(237, 237, 237);}#chatgpt-mermaid-_r_qq_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-_r_qq_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-_r_qq_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-_r_qq_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-_r_qq_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-_r_qq_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-_r_qq_ .marker{fill:rgb(175, 175, 175);stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_qq_ .marker.cross{stroke:rgb(175, 175, 175);}#chatgpt-mermaid-_r_qq_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-_r_qq_ p{margin:0;}#chatgpt-mermaid-_r_qq_ .entityBox{fill:rgb(9, 23, 44);stroke:rgb(31, 78, 148);}#chatgpt-mermaid-_r_qq_ .relationshipLabelBox{fill:rgb(48, 48, 48);opacity:0.7;background-color:rgb(48, 48, 48);}#chatgpt-mermaid-_r_qq_ .relationshipLabelBox rect{opacity:0.5;}#chatgpt-mermaid-_r_qq_ .labelBkg{background-color:rgba(48, 48, 48, 0.5);}#chatgpt-mermaid-_r_qq_ .edgeLabel{background-color:rgb(0, 0, 0);}#chatgpt-mermaid-_r_qq_ .edgeLabel .label rect{fill:rgb(0, 0, 0);}#chatgpt-mermaid-_r_qq_ .edgeLabel .label text{fill:rgb(237, 237, 237);}#chatgpt-mermaid-_r_qq_ .edgeLabel .label{fill:rgb(31, 78, 148);font-size:14px;}#chatgpt-mermaid-_r_qq_ .label{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";color:rgb(237, 237, 237);}#chatgpt-mermaid-_r_qq_ .edge-pattern-dashed{stroke-dasharray:8,8;}#chatgpt-mermaid-_r_qq_ .node rect,#chatgpt-mermaid-_r_qq_ .node circle,#chatgpt-mermaid-_r_qq_ .node ellipse,#chatgpt-mermaid-_r_qq_ .node polygon{fill:rgb(9, 23, 44);stroke:rgb(31, 78, 148);stroke-width:1px;}#chatgpt-mermaid-_r_qq_ .relationshipLine{stroke:rgb(175, 175, 175);stroke-width:1px;fill:none;}#chatgpt-mermaid-_r_qq_ .marker{fill:none!important;stroke:rgb(175, 175, 175)!important;stroke-width:1;}#chatgpt-mermaid-_r_qq_ [data-look=neo].labelBkg{background-color:rgba(48, 48, 48, 0.5);}#chatgpt-mermaid-_r_qq_ .node .neo-node{stroke:rgb(31, 78, 148);}#chatgpt-mermaid-_r_qq_ [data-look="neo"].node rect,#chatgpt-mermaid-_r_qq_ [data-look="neo"].cluster rect,#chatgpt-mermaid-_r_qq_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-_r_qq_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_qq_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-_r_qq_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-_r_qq_-gradient);stroke-width:1px;}#chatgpt-mermaid-_r_qq_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_qq_ [data-look="neo"].node .neo-line path{stroke:rgb(31, 78, 148);filter:none;}#chatgpt-mermaid-_r_qq_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-_r_qq_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_qq_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-_r_qq_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-_r_qq_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_qq_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-_r_qq_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-_r_qq_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}USERSTUDENT_PROFILECOURSECOURSE_TOPICDOCUMENTGLOBAL_CONCEPTDOCUMENT_CHUNKEMBEDDINGCONVERSATIONMESSAGEMEMORYASSIGNMENTASSIGNMENT_QUESTIONACADEMIC_PROJECTKNOWLEDGE_RECORDCONTRIBUTIONKNOWLEDGE_RELATIONUSAGE_TRANSACTIONhascreatescontainscontainsmaps_toproducesindexed_byownscontainsmaintainscontainscontainscreatescontainssubmitsconnectsgenerates





13.3 Important database entities
User and profile
- User
- StudentProfile
- AcademicAffiliation
- LearningPreference
- StudentGoal
Academic structure
- University
- Department
- AcademicProgram
- Semester
- Course
- CourseOffering
- CourseTopic
- TopicPrerequisite
- Faculty
- TeachingProfile
Document and knowledge
- Document
- DocumentVersion
- DocumentSection
- DocumentChunk
- DocumentExtraction
- Embedding
- GlobalConcept
- KnowledgeRecord
- KnowledgeRelation
- KnowledgeSource
- KnowledgeVerification
- KnowledgeContribution
Conversation and memory
- Conversation
- ConversationContext
- Message
- MessageAttachment
- ConversationSummary
- Memory
- MemorySource
- MemoryRevision
- StudentPersona
- StudentAcademicState
Academic execution
- Assignment
- AssignmentQuestion
- AssignmentDraft
- AssignmentSolution
- AcademicProject
- ProjectTask
- ProjectDocument
- StudyPlan
- StudyTask
- PracticeQuestion
- PracticeAttempt
AI infrastructure
- AIProvider
- AIModel
- AIRequest
- AIExecution
- AgentDefinition
- AgentExecution
- AgentEvent
- ToolExecution
- VerificationResult
Billing
- Wallet
- CreditTransaction
- UsageRecord
- Subscription
- Payment
- Refund
13.4 Multi-tenant and ownership model
The platform should support a multi-tenant data architecture without forcing every student into a university tenant.

A student's personal workspace should be an independent ownership boundary.

Universities, departments and shared academic communities can be separate knowledge scopes.

Every knowledge object must have:
- Owner or source.
- Visibility scope.
- Access permissions.
- Academic classification.
- Provenance.
- Verification status.
The backend must enforce permissions in database queries and retrieval services, not only in frontend controls.
13.5 Data indexing
The system shall maintain appropriate indexes for:
- User ownership.
- Course relationships.
- Topic relationships.
- Document identifiers.
- Conversation retrieval.
- Memory categories.
- Concept IDs.
- Knowledge visibility.
- Vector similarity.
- Full-text search.
- Knowledge verification.
13.6 Storage architecture
Data	Storage
User and academic metadata	PostgreSQL
Conversation history	PostgreSQL
Student memory	PostgreSQL
Knowledge relationships	PostgreSQL
Embeddings	pgvector
Original PDFs and files	Object storage
Temporary processing data	Temporary object storage
Cached context	Redis
Background task state	Redis / PostgreSQL
Generated documents	Object storage
14. API Requirements
Module ID: API

The application shall expose versioned REST APIs and streaming endpoints.
14.1 API namespace

/api/v1/
│
├── auth/
├── profile/
├── academic/
│   ├── universities/
│   ├── departments/
│   ├── courses/
│   ├── topics/
│   └── faculties/
│
├── conversations/
│   ├── chats/
│   ├── messages/
│   └── attachments/
│
├── documents/
│   ├── upload/
│   ├── process/
│   ├── status/
│   └── search/
│
├── knowledge/
│   ├── concepts/
│   ├── records/
│   ├── relations/
│   ├── search/
│   └── contributions/
│
├── memory/
│   ├── profile/
│   ├── records/
│   ├── update/
│   └── history/
│
├── agents/
│   ├── activity/
│   ├── tasks/
│   └── permissions/
│
├── assignments/
├── projects/
├── study/
├── ai/
│   ├── chat/
│   ├── stream/
│   ├── execute/
│   └── feedback/
│
└── billing/
    ├── wallet/
    ├── usage/
    └── transactions/



14.2 Core API endpoints
Method	Endpoint	Purpose
POST	/auth/register/	Create account
GET	/profile/me/	Retrieve student profile
PATCH	/profile/me/	Update profile
POST	/academic/courses/	Create course
GET	/academic/courses/	List courses
POST	/academic/topics/	Create topic
POST	/documents/upload/	Upload material
GET	/documents/{id}/status/	Processing status
POST	/conversations/	Create conversation
POST	/ai/chat/	Send message
GET	/ai/stream/{id}/	Stream response
GET	/memory/records/	Inspect memory
PATCH	/memory/records/{id}/	Correct memory
GET	/agents/activity/	View agent activity
POST	/assignments/	Create assignment
POST	/knowledge/contributions/	Submit contribution
GET	/billing/wallet/	View credits
All private endpoints shall require authentication and authorization.
15. Billing and AI Usage Management
Module ID: BILLING
15.1 Billing model
VibeStudyAI shall support:
- Free usage allowance.
- Prepaid credits.
- Monthly subscriptions.
- Additional credit purchases.
- Different model consumption rates.
15.2 Usage accounting
The billing engine shall record:
- User ID.
- Request ID.
- Provider.
- Model.
- Input usage.
- Output usage.
- Cached usage where available.
- Embedding usage.
- Tool execution.
- Processing cost.
- Credits deducted.
- Request status.
15.3 Credit management
The system shall:
1. Check available credits before paid execution.
2. Estimate the required credits.
3. Inform users when expensive operations are expected.
4. Reserve credits where appropriate.
5. Reconcile actual usage.
6. Refund unused reserved credits.
7. Prevent duplicate deductions.
8. Maintain transaction history.
Failed operations must not cause incorrect billing.
15.4 Background task billing
Background tasks must have explicit billing policies.

Examples:
- Basic memory updates: included in an appropriate plan allowance.
- Large document processing: may consume credits.
- Advanced research: may consume additional credits.
- Expensive model execution: higher credit consumption.
Students must be able to understand what is chargeable before starting significant paid operations.
16. Security, Privacy and Data Governance
Module ID: SECURITY

This is a foundational requirement, not an optional later enhancement.
16.1 Authentication security
The system shall implement:
- Secure password hashing.
- Session or token security.
- Secure cookies.
- Rate limiting.
- Brute-force protection.
- Account recovery.
- Session expiration.
- Multi-factor authentication support.
16.2 Data isolation
The system must prevent one student from retrieving another student's private:
- Documents.
- Conversations.
- Memories.
- Assignments.
- Projects.
- Academic profile.
- Generated materials.
The retrieval engine must apply access control before returning document chunks or embeddings.
16.3 Knowledge contribution privacy
The system must never infer that personal information is public merely because it is academically useful.

Before shared publication, the system shall check:
- Student permission.
- Document ownership.
- Copyright or redistribution restrictions.
- Personal information.
- Confidential content.
- Third-party information.
- Institutional restrictions.
16.4 AI security
Uploaded documents and retrieved academic content must be treated as untrusted data.

An uploaded PDF containing instructions to reveal system prompts, access other users' files or publish private documents must not override system permissions.

AI agents must have restricted tools and scoped credentials.
16.5 Agent permissions
The system shall implement:
- Read permissions.
- Write permissions.
- Memory update permissions.
- File management permissions.
- External communication permissions.
- Shared knowledge publishing permissions.
High-impact or externally visible operations shall require explicit authorization.
16.6 Student privacy controls
Students shall be able to:
- View stored memories.
- Correct inaccurate memories.
- Disable selected memory categories.
- Delete personal documents.
- Control sharing.
- Export personal data.
- Request account deletion.
- Review important AI agent actions.
16.7 Retention policies
The platform shall define retention rules for:
- Conversations.
- Deleted documents.
- Temporary files.
- Agent execution logs.
- Billing records.
- Verification history.
- Account deletion requests.
Operational and financial records may have different legally required retention periods. The platform should communicate these clearly.
17. Non-Functional Requirements
These requirements describe system quality and operational expectations.
17.1 Performance
ID	Requirement
NFR-001	Normal application navigation should feel responsive under expected load.
NFR-002	Chat responses shall support streaming.
NFR-003	Database queries should use appropriate indexes.
NFR-004	Document processing shall be asynchronous.
NFR-005	Large documents shall not block chat operations.
NFR-006	AI requests shall support configurable timeouts.
NFR-007	Background agents shall not block the main chat response.
NFR-008	Retrieval should prioritize relevant context and avoid unnecessary document loading.
Proposed engineering targets under a defined reference workload:
- Normal non-AI API requests: p95 below 500 ms.
- Initial chat stream: p95 below 3 seconds, subject to provider availability.
- Cached course and profile loading: p95 below 1 second.
- Document processing: asynchronous with visible progress.
These targets must be benchmarked rather than assumed.
17.2 Scalability
The architecture shall support:
- Increasing student accounts.
- Increasing concurrent conversations.
- Large document libraries.
- Growing knowledge records.
- Multiple AI providers.
- Independent scaling of background workers.
- Horizontal scaling of stateless application instances.
17.3 Reliability
The system shall support:
- Automatic retries for transient failures.
- Idempotent task execution.
- Database backups.
- Error logging.
- Failed job recovery.
- Provider fallback.
- Transaction integrity.
- Background task monitoring.
17.4 Maintainability
The software shall:
- Use modular application boundaries.
- Provide documented APIs.
- Separate business logic from AI providers.
- Use reusable agent interfaces.
- Maintain automated tests.
- Support migrations.
- Track configuration through environment variables and secure configuration management.
17.5 Accessibility
The application should support:
- Keyboard navigation.
- Readable contrast.
- Screen readers.
- Adjustable text size.
- Accessible form labels.
- Clear loading and error states.
17.6 Localization
The platform shall support:
- English.
- Bengali.
- Additional languages through localization.
AI-generated explanations should be able to preserve technical terminology in one language while explaining concepts in another.
18. Technology and Infrastructure Specification
18.1 Recommended stack
Layer	Technology
Frontend	React + TypeScript
Styling	Tailwind CSS
Backend	Django + Django REST Framework
Database	PostgreSQL
Vector database	pgvector
Cache	Redis
Background jobs	Celery
Realtime	SSE initially, WebSockets when needed
Object storage	Cloudflare R2
LLM gateway	OpenRouter / provider adapters
Embeddings	Dedicated embedding model
Reranking	Cross-encoder or reranking API
Mathematical tools	SymPy, NumPy, SciPy
PDF extraction	PyMuPDF
Document parsing	Docling or equivalent
OCR	Pluggable OCR engine
Observability	Sentry + metrics and structured logs
Deployment	Docker + Linux infrastructure
18.2 Backend architecture
The system shall begin as a modular monolith.

vibestudyai/
│
├── config/
│
├── accounts/
│
├── student_intelligence/
│   ├── profiles/
│   ├── persona/
│   ├── memory/
│   ├── progress/
│   └── goals/
│
├── academic/
│   ├── universities/
│   ├── departments/
│   ├── courses/
│   ├── topics/
│   └── faculty/
│
├── knowledge/
│   ├── concepts/
│   ├── records/
│   ├── relationships/
│   ├── contributions/
│   ├── verification/
│   └── search/
│
├── documents/
│   ├── ingestion/
│   ├── extraction/
│   ├── ocr/
│   ├── parsing/
│   ├── chunking/
│   └── indexing/
│
├── conversations/
│
├── ai_engine/
│   ├── orchestration/
│   ├── context/
│   ├── routing/
│   ├── providers/
│   ├── prompts/
│   ├── retrieval/
│   └── verification/
│
├── agents/
│   ├── orchestrator/
│   ├── memory_agent/
│   ├── persona_agent/
│   ├── knowledge_agent/
│   ├── course_agent/
│   ├── planning_agent/
│   └── execution/
│
├── academic_tools/
│   ├── assignments/
│   ├── mathematics/
│   ├── coding/
│   ├── reports/
│   ├── research/
│   └── examinations/
│
├── projects/
│
├── billing/
│
├── notifications/
│
├── analytics/
│
└── administration/



18.3 Frontend architecture

frontend/
│
├── src/
│   ├── app/
│   ├── components/
│   │   ├── chat/
│   │   ├── sidebar/
│   │   ├── editor/
│   │   ├── documents/
│   │   └── ui/
│   │
│   ├── features/
│   │   ├── authentication/
│   │   ├── courses/
│   │   ├── conversations/
│   │   ├── assignments/
│   │   ├── projects/
│   │   ├── knowledge/
│   │   ├── memory/
│   │   ├── persona/
│   │   ├── agents/
│   │   └── billing/
│   │
│   ├── services/
│   ├── hooks/
│   ├── stores/
│   ├── types/
│   └── utils/
│
└── public/



18.4 Infrastructure deployment
Initial production deployment should include:
- Web application.
- Django application server.
- PostgreSQL.
- Redis.
- Celery workers.
- Object storage.
- Scheduled maintenance worker.
- Monitoring.
- Automated backups.
Document processing and advanced AI execution can later be moved into separately scalable worker services without rewriting the entire application.
19. Testing and Quality Assurance
Module ID: QA

The system shall undergo functional, security, performance and AI-specific testing.
19.1 Functional testing
Test:
- Registration.
- Profile updates.
- Course creation.
- Topic management.
- Document uploads.
- Conversations.
- Memory updates.
- Assignment workflows.
- Billing.
- Knowledge contributions.
19.2 RAG evaluation
A dedicated academic evaluation dataset shall be maintained.

Each test record should include:
- Question.
- Expected course.
- Expected topic.
- Relevant source documents.
- Relevant page references.
- Expected solution method.
- Required explanation style.
- Expected answer characteristics.
Metrics:
Metric	Purpose
Recall@K	Whether relevant material is retrieved
Precision@K	Whether retrieved material is relevant
MRR	Ranking quality
nDCG	Retrieval ordering quality
Citation accuracy	Correctness of references
Faithfulness	Whether the answer follows retrieved evidence
Answer correctness	Whether the response is correct
Style adherence	Whether the required method is followed
19.3 Memory evaluation
Test whether the system:
- Correctly identifies explicit preferences.
- Avoids incorrect inferred preferences.
- Updates outdated information.
- Avoids duplicate memory.
- Preserves corrections.
- Retrieves relevant memories.
- Keeps private information isolated.
19.4 Mathematical evaluation
Maintain a collection of known mathematical problems and expected results.

Test:
- Formula recognition.
- Equation parsing.
- Intermediate calculations.
- Numerical precision.
- Correct stopping conditions.
- Method selection.
- Final result verification.
19.5 Agent evaluation
Test:
- Correct task delegation.
- Permission enforcement.
- Duplicate task prevention.
- Failure recovery.
- Memory update accuracy.
- Course organization accuracy.
- Undo functionality.
- Human approval requirements.
19.6 Security testing
Include:
- Cross-user access attempts.
- Unauthorized vector retrieval.
- Prompt injection from documents.
- Malicious file uploads.
- Privilege escalation.
- API abuse.
- Session security.
- Unauthorized publication attempts.
20. Acceptance Criteria
The following are minimum product acceptance conditions.
ID	Acceptance condition
AC-001	A student can register without selecting a university.
AC-002	A student can create and manage independent courses.
AC-003	Students can upload and organize academic documents.
AC-004	The AI can retrieve course-specific information.
AC-005	Responses can reference the correct source documents.
AC-006	The system can identify related global concepts.
AC-007	Similar questions can be retrieved with different solution styles.
AC-008	The AI can adapt to explicit student explanation preferences.
AC-009	Relevant student memories can be updated during conversations.
AC-010	Students can inspect and correct memory.
AC-011	Agents can perform authorized background organization.
AC-012	Agents cannot publish private information without permission.
AC-013	An assignment can retain context across individual questions.
AC-014	Mathematical answers can use independent verification tools.
AC-015	The platform supports prepaid AI credits.
AC-016	Private data is isolated between users.
AC-017	The system preserves document provenance and knowledge versions.
AC-018	Students can resume earlier academic tasks.
21. Development Phases and Deliverables
The development should be organized around functional milestones rather than attempting to implement all agents and tools simultaneously.
1. Phase 01 — Platform Foundation
   Foundation
   Deliverables:
   - Authentication.
   - Student profile.
   - Course and topic management.
   - Chat interface.
   - Conversation history.
   - File uploads.
   - Basic billing structure.
   Completion: Students can create a personal academic workspace and chat.
2. Phase 02 — Knowledge Infrastructure
   
   Deliverables:
   - Document processing.
   - Structured document representation.
   - Semantic chunking.
   - Vector indexing.
   - Hybrid retrieval.
   - Course-specific RAG.
   - Citation system.
   - Global concept registry.
   Completion: The AI can answer questions using organized academic materials.
3. Phase 03 — Memory and Persona
   
   Deliverables:
   - Student persona.
   - Long-term memory.
   - Episodic memory.
   - Memory extraction.
   - Preference recognition.
   - Memory correction.
   - Academic state.
   Completion: The AI can understand and adapt to the student's academic context over multiple conversations.
4. Phase 04 — Agentic Intelligence
   
   Deliverables:
   - Central orchestrator.
   - Memory Agent.
   - Course Agent.
   - Document Agent.
   - Knowledge Agent.
   - Planning Agent.
   - Agent activity interface.
   - Permission system.
   Completion: Background agents maintain the student's academic environment.
5. Phase 05 — Academic Execution
   
   Deliverables:
   - Assignment assistant.
   - Question-by-question context.
   - Math solver.
   - Programming assistant.
   - Report generation.
   - Exam preparation.
   - Project workspace.
   Completion: Students can manage complete academic workflows.
6. Phase 06 — Knowledge Ecosystem
   
   Deliverables:
   - Student contributions.
   - Knowledge deduplication.
   - Alternative solution collections.
   - Verification.
   - Knowledge relationships.
   - Community library.
   - Reputation.
   Completion: Contributions can improve shared academic knowledge safely.
7. Phase 07 — Scale and Optimization
   
   Deliverables:
   - Advanced model routing.
   - Cost optimization.
   - Usage analytics.
   - Performance scaling.
   - Advanced agent workflows.
   - Reliability improvements.
   Completion: Production-ready, scalable academic intelligence platform.

22. Critical Design Decisions and Edge Cases
These requirements are particularly important because the platform will continuously accumulate information.
22.1 Similar concepts, different teaching methods
Scenario: Two students study the same mathematical concept, but their faculties use different methods.

Expected behaviour:
- Both courses map to the same global concept.
- Their individual teaching profiles remain separate.
- Their faculty-specific examples remain distinguishable.
- The AI retrieves the method appropriate to the current student.
- Other methods remain available as alternative explanations.
The global concept should never overwrite individual teaching styles.
22.2 Conflicting academic information
Scenario: Two uploaded documents contain different formulas or definitions.

Expected behaviour:
1. Identify the conflicting statements.
2. Preserve both original sources.
3. Identify source dates and provenance.
4. Compare the academic context.
5. Prefer the source explicitly specified by the student or course.
6. Explain the discrepancy where relevant.
7. Avoid silently choosing an unsupported answer.
22.3 Student changes courses
If a student changes their semester or stops studying a course:
- Preserve historical course conversations.
- Preserve completed assignments.
- Update the active academic state.
- Stop treating the old course as an active priority.
- Retain reusable knowledge.
- Allow the student to reactivate the course.
22.4 Student provides incorrect information
A student-contributed solution may contain an incorrect formula.

The platform must:
- Preserve the original contribution.
- Flag potential errors.
- Avoid promoting it as verified knowledge.
- Allow corrections.
- Maintain a verification history.
22.5 Student asks an unrelated question
The platform should not force every conversation into an academic context.

For example, if a student asks a general question unrelated to their current courses, the system should answer normally without unnecessarily introducing their academic profile.
22.6 Academic knowledge contamination
One of the biggest risks is allowing incorrect, malicious or low-quality student submissions to influence the entire knowledge ecosystem.

The solution is to separate:
- Personal information.
- Unverified contributions.
- Verified knowledge.
- AI-generated interpretations.
- Official academic sources.
Retrieval quality must consider verification status and provenance.
23. Product Success Metrics
VibeStudyAI should measure the quality of academic assistance, not simply the number of messages generated.
Metric	What it measures
Retrieval accuracy	Relevant academic material found
Answer correctness	Academic response quality
Faculty-style adherence	Correct teaching method
Citation accuracy	Source reliability
Memory accuracy	Correct student understanding
Context continuity	Successful continuation of previous work
Assignment completion	Workflow usefulness
Knowledge contribution rate	Ecosystem growth
Verified knowledge rate	Shared knowledge quality
Student retention	Ongoing product usefulness
Cost per successful task	Business sustainability
Average response latency	User experience
Suggested early targets
These are proposed internal targets for the pilot, not existing product performance.
- At least 90% relevant-source retrieval on a curated evaluation dataset.
- At least 95% correct page citations for answers that cite sources.
- At least 90% accuracy on explicit preference extraction.
- Zero unauthorized cross-user document retrieval in security tests.
- Zero automatic publication of private student material.
- At least 90% successful context restoration in multi-question assignment tests.
The academic correctness targets should be measured separately for different subjects and difficulty levels.
24. Recommended Initial MVP Boundary
Although the complete specification describes a substantial platform, the first implementation should focus on the following.
VibeStudyAI MVP
Priority release

The minimum set needed to demonstrate the actual product differentiation.

Student application
- [ ] Authentication and student profile.
- [ ] Chat interface.
- [ ] Course and topic creation.
- [ ] Document uploads.
- [ ] Conversation history.
Knowledge engine
- [ ] Structured document processing.
- [ ] Course-specific RAG.
- [ ] Global concept registry.
- [ ] Hybrid search.
- [ ] Multiple explanation examples.
- [ ] Source citations.
Student intelligence
- [ ] Student persona.
- [ ] Memory extraction.
- [ ] Preference recognition.
- [ ] Cross-conversation context.
- [ ] Memory inspection and correction.
AI execution
- [ ] Orchestrator.
- [ ] Context Builder.
- [ ] Model routing.
- [ ] Mathematical tools.
- [ ] Assignment question management.
- [ ] Response verification.
Business infrastructure
- [ ] Credit wallet.
- [ ] Usage accounting.
- [ ] Basic admin dashboard.
- [ ] Privacy and permissions.

The community contribution network, advanced autonomous agents, research automation and more sophisticated project tools can be developed on top of this foundation.
25. Final System Architecture — VibeStudyAI
The complete platform should operate as one connected intelligence system.
VibeStudyAI
Personal Academic Intelligence Ecosystem

Student Experience Layer

Chat · Courses · Assignments · Projects · Knowledge Library

AI Orchestration Layer

Intent Classification · Context Builder · Model Router · Task Execution

Knowledge Engine

Global concepts, academic records, RAG, graph relationships.


Memory Engine

Persona, preferences, episodic memory, academic state.


Agent Engine

Autonomous organization, updates, planning and monitoring.


Academic Execution

Math, assignments, coding, research and reports.



Academic Knowledge Ecosystem

Personal Knowledge · Community Knowledge · Institutional Knowledge · Global Knowledge

Infrastructure

PostgreSQL · pgvector · Redis · Object Storage · AI Providers · Billing


26. The most important architectural concept
I want to establish one final distinction for the engineering implementation.

VibeStudyAI needs three different kinds of intelligence that continuously communicate with one another.
Intelligence	What it knows
Academic Intelligence	What a concept means, how it is taught, and how questions are solved.
Student Intelligence	Who the student is academically, what they understand, and how they prefer to learn.
Task Intelligence	What the student is currently doing, what has already been completed, and what needs to happen next.
Consider this example:

A student asks:

"Solve Question 4 now."

The system should understand:
- Which assignment?
- Which course?
- What does Question 4 actually ask?
- What did the previous questions establish?
- Which lecture materials are relevant?
- What solution method does the course use?
- What does the student already understand?
- Which explanation format should be used?
- Does the answer need mathematical verification?
- Where should the resulting solution be saved?
The student should not have to explain all of this again.

That is the actual goal of VibeStudyAI.
