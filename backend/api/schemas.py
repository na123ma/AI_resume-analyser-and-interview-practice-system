from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]
Technology = Literal['Python', 'JavaScript', 'React', 'Django', 'SQL', 'Java']
ExamSkill = Literal[
    'Python', 'JavaScript', 'TypeScript', 'Java', 'C++', 'C#', 'Go', 'PHP', 'Ruby', 'Rust', 'Kotlin', 'Swift',
    'HTML', 'CSS', 'React', 'Angular', 'Vue', 'Svelte', 'Next.js',
    'Django', 'Flask', 'FastAPI', 'Node.js', 'Express', 'Spring Boot', '.NET', 'Laravel', 'ASP.NET', 'REST APIs', 'GraphQL',
    'pytest', 'Jest', 'Vitest', 'Playwright', 'Cypress', 'Selenium', 'JUnit',
    'SQL', 'PostgreSQL', 'MySQL', 'SQLite', 'MongoDB', 'Redis',
]
Language = Literal['Python', 'JavaScript', 'Java', 'C++']
Difficulty = Literal['easy', 'medium', 'hard']


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Register(StrictModel):
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    email: Text
    password: Annotated[str, StringConstraints(min_length=10, max_length=128)]
    confirm_password: str
    leaderboard_opt_in: bool = False


class Login(StrictModel):
    email: Text
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class ResumeEntry(StrictModel):
    title: Text = ''
    organization: Text = ''
    location: Text = ''
    start: Text = ''
    end: Text = ''
    details: LongText = ''


class ResumeExtraSection(StrictModel):
    id: Annotated[str, StringConstraints(min_length=1, max_length=40, pattern=r'^[a-z0-9_-]+$')]
    type: Literal['languages', 'interests', 'courses', 'awards', 'organisations', 'publications', 'references', 'declaration', 'custom']
    title: Text
    content: LongText


class ResumeDraft(StrictModel):
    title: Text = 'My resume'
    template: Literal['classic', 'modern', 'compact', 'executive', 'academic', 'technical', 'minimalist', 'bold', 'elegant', 'entry-level'] = 'classic'
    full_name: Text = ''
    role_name: Text = ''
    email: Text = ''
    phone: Text = ''
    location: Text = ''
    links: Annotated[str, StringConstraints(max_length=800)] = ''
    summary: LongText = ''
    skills: list[Text] = Field(default_factory=list, max_length=60)
    education: list[ResumeEntry] = Field(default_factory=list, max_length=10)
    experience: list[ResumeEntry] = Field(default_factory=list, max_length=20)
    projects: list[ResumeEntry] = Field(default_factory=list, max_length=20)
    certifications: list[Text] = Field(default_factory=list, max_length=20)
    optional_sections: list[ResumeExtraSection] = Field(default_factory=list, max_length=20)
    section_order: list[Annotated[str, StringConstraints(min_length=1, max_length=40)]] = Field(
        default_factory=lambda: ['summary', 'skills', 'experience', 'projects', 'education', 'certifications'],
        max_length=40,
    )

    @model_validator(mode='after')
    def valid_section_order(self):
        core = {'summary', 'skills', 'experience', 'projects', 'education', 'certifications'}
        optional_ids = [section.id for section in self.optional_sections]
        known = core | set(optional_ids)
        if len(optional_ids) != len(set(optional_ids)):
            raise ValueError('Resume section IDs must be unique.')
        if len(self.section_order) != len(set(self.section_order)) or not core.issubset(self.section_order):
            raise ValueError('Keep each standard resume section exactly once in the section order.')
        if set(self.section_order) != known:
            raise ValueError('The section order must include each saved optional section exactly once.')
        return self


class StartExam(StrictModel):
    technology: ExamSkill
    mode: Literal['ranked'] = 'ranked'
    use_ai: bool = True
    monitoring_consent: bool = False
    fullscreen: bool = False


class Answer(StrictModel):
    question_id: Text
    option: int = Field(ge=0, le=3, strict=True)


class ExamEvent(StrictModel):
    event_id: Annotated[str, StringConstraints(min_length=1, max_length=80)]
    kind: Literal['visibility_lost', 'fullscreen_exit', 'paste_attempt', 'copy_attempt', 'connection_gap', 'multiple_faces', 'external_voice', 'monitoring_unavailable']


class MCQ(StrictModel):
    question: Annotated[str, StringConstraints(min_length=10, max_length=1200)]
    options: list[Text] = Field(min_length=4, max_length=4)
    correct: int = Field(ge=0, le=3, strict=True)
    explanation: Annotated[str, StringConstraints(min_length=10, max_length=1500)]

    @model_validator(mode='after')
    def unique_options(self):
        if len(set(o.casefold() for o in self.options)) != 4:
            raise ValueError('Options must be distinct')
        return self


class QuestionSet(StrictModel):
    questions: list[MCQ] = Field(min_length=30, max_length=30)

    @model_validator(mode='after')
    def distinct(self):
        if len({q.question.casefold() for q in self.questions}) != 30:
            raise ValueError('All 30 questions must be distinct')
        return self


class StartInterview(StrictModel):
    use_ai: bool = True
    target_role: Text = ''


class InterviewQuestionSet(StrictModel):
    questions: list[Annotated[str, StringConstraints(min_length=20, max_length=1200)]] = Field(min_length=15, max_length=20)

    @model_validator(mode='after')
    def distinct(self):
        if len({question.casefold() for question in self.questions}) != len(self.questions):
            raise ValueError('Interview questions must be distinct.')
        opening = self.questions[0].casefold()
        if not any(prompt in opening for prompt in ('tell me about yourself', 'introduce yourself', 'your background')):
            raise ValueError('The first interview question must ask for a self-introduction.')
        return self


class InterviewAnswer(StrictModel):
    answer: Annotated[str, StringConstraints(strip_whitespace=True, max_length=6000)] = ''
    turn: int = Field(ge=0, le=19)
    skip: bool = False

    @model_validator(mode='after')
    def valid_submission(self):
        if self.skip and self.answer:
            raise ValueError('A skipped question cannot include an answer.')
        if not self.skip and not self.answer:
            raise ValueError('Provide an answer or skip this question.')
        return self


class InterviewFeedback(StrictModel):
    technical: int = Field(ge=0, le=100)
    clarity: int = Field(ge=0, le=100)
    examples: int = Field(ge=0, le=100)
    feedback: LongText
    ideal_answer: LongText
    next_question: Annotated[str, StringConstraints(min_length=10, max_length=1200)]


class InterviewCoaching(StrictModel):
    summary: LongText
    strengths: list[LongText] = Field(min_length=1, max_length=4)
    improvements: list[LongText] = Field(min_length=1, max_length=5)
    practice_plan: list[LongText] = Field(min_length=1, max_length=5)


class ResumeAdvice(StrictModel):
    summary: LongText
    recommendations: list[LongText] = Field(min_length=1, max_length=8)


class StartCoding(StrictModel):
    language: Language
    skill: ExamSkill | None = None
    difficulty: Literal['easy', 'medium', 'hard', 'progression'] = 'progression'
    use_ai: bool = False


class CodeCase(StrictModel):
    stdin: Annotated[str, StringConstraints(max_length=4000)]
    expected: Annotated[str, StringConstraints(max_length=4000)]


class CodeProblem(StrictModel):
    difficulty: Literal['easy', 'medium', 'hard']
    title: Text
    description: LongText
    constraints: LongText
    starter: Annotated[str, StringConstraints(max_length=8000)]
    reference_solution: Annotated[str, StringConstraints(min_length=10, max_length=12000)]
    tests: list[CodeCase] = Field(min_length=5, max_length=7)


class CodeSet(StrictModel):
    questions: list[CodeProblem] = Field(min_length=10, max_length=10)

    @model_validator(mode='after')
    def progressive_unique_set(self):
        expected = ['easy'] * 3 + ['medium'] * 4 + ['hard'] * 3
        if [question.difficulty for question in self.questions] != expected:
            raise ValueError('Coding challenges must progress through 3 easy, 4 medium, and 3 hard questions.')
        if len({question.title.casefold() for question in self.questions}) != 10:
            raise ValueError('Coding challenge titles must be unique.')
        return self


class CodeSubmission(StrictModel):
    question_id: Text
    source: Annotated[str, StringConstraints(min_length=1, max_length=20000)]
    mode: Literal['run', 'submit'] = 'submit'
