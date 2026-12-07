import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowDown, ArrowUp, Check, Download, Link2, Mail, MapPin, Phone, Plus, Save, Trash2 } from 'lucide-react';
import { api, download } from '../api';
import { Alert, Badge, Button, Field, Heading, Loading, Select } from '../components/UI';
import './BuilderWorkspace.css';

const CORE_SECTIONS = ['summary', 'skills', 'experience', 'projects', 'education', 'certifications'];
const SECTION_LABELS = {
  summary: 'Professional summary', skills: 'Skills', experience: 'Professional experience',
  projects: 'Projects', education: 'Education', certifications: 'Certifications',
};
const OPTIONAL_TYPES = [
  { id: 'languages', name: 'Languages', placeholder: 'English - Native\nFrench - Intermediate' },
  { id: 'interests', name: 'Interests', placeholder: 'Open-source projects, mentoring, accessibility' },
  { id: 'courses', name: 'Courses', placeholder: 'Course name - Provider - Year' },
  { id: 'awards', name: 'Awards', placeholder: 'Award - Issuer - Year' },
  { id: 'organisations', name: 'Organisations', placeholder: 'Organisation - Role - Dates' },
  { id: 'publications', name: 'Publications', placeholder: 'Title - Publisher - Date - URL' },
  { id: 'references', name: 'References', placeholder: 'Name - Role - Contact details' },
  { id: 'declaration', name: 'Declaration', placeholder: 'Optional declaration text' },
  { id: 'custom', name: 'Custom section', placeholder: 'Add relevant details, one item per line' },
];
const TEMPLATES = [
  { id: 'classic', name: 'Classic', note: 'Traditional hierarchy', marks: 3 },
  { id: 'modern', name: 'Modern', note: 'Clean color accents', marks: 4 },
  { id: 'compact', name: 'Compact', note: 'More room for detail', marks: 5 },
  { id: 'executive', name: 'Executive', note: 'Measured and refined', marks: 3 },
  { id: 'academic', name: 'Academic', note: 'Research-led structure', marks: 4 },
  { id: 'technical', name: 'Technical', note: 'Skills-forward layout', marks: 5 },
  { id: 'minimalist', name: 'Minimalist', note: 'Quiet, precise spacing', marks: 3 },
  { id: 'bold', name: 'Bold', note: 'Confident section rhythm', marks: 4 },
  { id: 'elegant', name: 'Elegant', note: 'Serif-led typography', marks: 3 },
  { id: 'entry-level', name: 'Entry-level', note: 'Projects and education', marks: 5 },
];
const EMPTY = {
  title: 'My resume', template: 'classic', full_name: '', role_name: '', email: '', phone: '', location: '', links: '',
  summary: '', skills: [], education: [], experience: [], projects: [], certifications: [], optional_sections: [],
  section_order: CORE_SECTIONS,
};
const BLANK_ENTRY = { title: '', organization: '', location: '', start: '', end: '', details: '' };

function createOptionalSectionId() {
  return globalThis.crypto?.randomUUID?.() || `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
}

function normalizeDraft(value) {
  const remappedIds = new Map();
  const optionalSections = (value.optional_sections || []).map(section => {
    if (typeof section.id === 'string' && section.id.length <= 40 && /^[a-z0-9_-]+$/.test(section.id)) return section;
    const id = createOptionalSectionId();
    remappedIds.set(section.id, id);
    return { ...section, id };
  });
  const sectionOrder = value.section_order || [...CORE_SECTIONS, ...optionalSections.map(section => section.id)];
  return {
    ...EMPTY,
    ...value,
    optional_sections: optionalSections,
    section_order: sectionOrder.map(sectionId => remappedIds.get(sectionId) || sectionId),
  };
}

function resumePdfFilename(title) {
  const safeTitle = title.trim().replace(/[<>:"/\\|?*\u0000-\u001f]/g, '').replace(/[. ]+$/g, '').trim();
  return `${safeTitle || 'Resume'} - Skillentra AI.pdf`;
}

function displayTitle(data, sectionId) {
  return SECTION_LABELS[sectionId] || data.optional_sections.find(section => section.id === sectionId)?.title || 'Resume section';
}

export default function BuilderWorkspace({ user }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState({ ...EMPTY, full_name: user.full_name, email: user.email });
  const [drafts, setDrafts] = useState([]);
  const [newSection, setNewSection] = useState('interests');
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  useEffect(() => {
    api('/drafts').then(result => setDrafts(result.items)).catch(e => setError(e.message));
    if (id) {
      setLoading(true);
      api('/drafts/' + id).then(result => setData(normalizeDraft(result.data)))
        .catch(e => setError(e.message)).finally(() => setLoading(false));
    } else {
      setData({ ...EMPTY, full_name: user.full_name, email: user.email });
    }
  }, [id, user.email, user.full_name]);

  function change(key, value) {
    setData(current => ({ ...current, [key]: value }));
    setMessage('Unsaved changes');
  }

  function moveSection(sectionId, direction) {
    const currentIndex = data.section_order.indexOf(sectionId);
    const nextIndex = currentIndex + direction;
    if (nextIndex < 0 || nextIndex >= data.section_order.length) return;
    const order = [...data.section_order];
    [order[currentIndex], order[nextIndex]] = [order[nextIndex], order[currentIndex]];
    change('section_order', order);
  }

  function addSection() {
    if (data.optional_sections.length >= 20) return;
    const type = OPTIONAL_TYPES.find(option => option.id === newSection);
    if (!type) return;
    const id = createOptionalSectionId();
    change('optional_sections', [...data.optional_sections, { id, type: type.id, title: type.name, content: '' }]);
    change('section_order', [...data.section_order, id]);
  }

  function removeSection(sectionId) {
    change('optional_sections', data.optional_sections.filter(section => section.id !== sectionId));
    change('section_order', data.section_order.filter(item => item !== sectionId));
  }

  function updateOptional(sectionId, key, value) {
    change('optional_sections', data.optional_sections.map(section => section.id === sectionId ? { ...section, [key]: value } : section));
  }

  function updateEntry(section, index, key, value) {
    change(section, data[section].map((item, itemIndex) => itemIndex === index ? { ...item, [key]: value } : item));
  }

  async function persist() {
    const result = await api('/drafts' + (id ? '/' + id : ''), { method: id ? 'PUT' : 'POST', body: data });
    if (!id) navigate('/builder/' + result.id, { replace: true });
    setMessage('Saved to your account');
    return result.id;
  }

  async function save() {
    setBusy(true);
    setError('');
    try { await persist(); } catch (e) { setError(e.message); } finally { setBusy(false); }
  }

  async function exportPDF() {
    setBusy(true);
    setError('');
    try {
      if (!data.full_name.trim()) throw new Error('Enter your name before downloading.');
      const draftId = await persist();
      const blob = await api(`/drafts/${draftId}/pdf`, { blob: true });
      download(blob, resumePdfFilename(data.title));
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }

  async function removeDraft() {
    if (!id || !confirm('Delete this saved resume?')) return;
    try { await api('/drafts/' + id, { method: 'DELETE' }); navigate('/builder'); }
    catch (e) { setError(e.message); }
  }

  function renderEditor(sectionId) {
    if (sectionId === 'summary') return <Field label="Professional summary"><textarea rows={4} maxLength={4000} value={data.summary} onChange={event => change('summary', event.target.value)} placeholder="Your focus, relevant strengths, and the value you bring." /></Field>;
    if (sectionId === 'skills') return <Field label="Skills, separated by commas"><textarea rows={3} value={data.skills.join(', ')} onChange={event => change('skills', event.target.value.split(',').slice(0, 60))} placeholder="Python, Django, project planning" /></Field>;
    if (sectionId === 'certifications') return <Field label="One certification per line"><textarea rows={3} value={data.certifications.join('\n')} onChange={event => change('certifications', event.target.value.split('\n').slice(0, 20))} placeholder="Certification - Issuer - Year" /></Field>;

    if (['experience', 'projects', 'education'].includes(sectionId)) {
      const entries = data[sectionId];
      const limit = sectionId === 'education' ? 10 : 20;
      return <>
        <div className="builder-section-action"><p className="muted small">{sectionId === 'experience' ? 'Describe your responsibilities and measurable results.' : sectionId === 'projects' ? 'Show the work, tools, and impact behind each project.' : 'Include your qualification, institution, and relevant details.'}</p><Button variant="secondary" onClick={() => change(sectionId, [...entries, { ...BLANK_ENTRY }])} disabled={entries.length >= limit}><Plus size={16} /> Add entry</Button></div>
        {entries.map((entry, index) => <div className="builder-entry" key={`${sectionId}-${index}`}>
          <div className="builder-entry-heading"><strong>{sectionId === 'education' ? 'Education' : sectionId === 'projects' ? 'Project' : 'Position'} {index + 1}</strong><button className="icon-button" onClick={() => change(sectionId, entries.filter((_, itemIndex) => itemIndex !== index))} aria-label={`Remove ${sectionId} ${index + 1}`}><Trash2 size={16} /></button></div>
          <div className="form-grid"><Field label={sectionId === 'education' ? 'Degree or qualification' : sectionId === 'projects' ? 'Project name' : 'Job title'} value={entry.title} onChange={event => updateEntry(sectionId, index, 'title', event.target.value)} /><Field label={sectionId === 'education' ? 'School or institution' : sectionId === 'projects' ? 'Technology or link' : 'Company'} value={entry.organization} onChange={event => updateEntry(sectionId, index, 'organization', event.target.value)} /></div>
          <div className="form-grid"><Field label="Start" value={entry.start} onChange={event => updateEntry(sectionId, index, 'start', event.target.value)} /><Field label="End" value={entry.end} onChange={event => updateEntry(sectionId, index, 'end', event.target.value)} /></div>
          <Field label="Location" value={entry.location} onChange={event => updateEntry(sectionId, index, 'location', event.target.value)} />
          <Field label="Details, one bullet per line"><textarea rows={4} maxLength={4000} value={entry.details} onChange={event => updateEntry(sectionId, index, 'details', event.target.value)} placeholder="What you delivered, how you did it, and the result." /></Field>
        </div>)}
        {!entries.length && <p className="builder-empty">Add an entry when you have relevant details to share.</p>}
      </>;
    }

    const optional = data.optional_sections.find(section => section.id === sectionId);
    if (!optional) return null;
    const type = OPTIONAL_TYPES.find(item => item.id === optional.type);
    return <>
      <Field label="Section heading" value={optional.title} maxLength={300} onChange={event => updateOptional(sectionId, 'title', event.target.value)} />
      <Field label="Content, one item per line"><textarea rows={4} maxLength={4000} value={optional.content} onChange={event => updateOptional(sectionId, 'content', event.target.value)} placeholder={type?.placeholder || OPTIONAL_TYPES.find(item => item.id === 'custom').placeholder} /></Field>
      <p className="builder-field-note">Only include details relevant to the role. This section stays selectable text in your PDF.</p>
    </>;
  }

  function renderPreviewSection(sectionId) {
    if (sectionId === 'summary') return data.summary && <section key={sectionId}><h2>{SECTION_LABELS[sectionId]}</h2><p>{data.summary}</p></section>;
    if (sectionId === 'skills') return data.skills.some(skill => skill.trim()) && <section key={sectionId}><h2>{SECTION_LABELS[sectionId]}</h2><p>{data.skills.filter(skill => skill.trim()).join(', ')}</p></section>;
    if (sectionId === 'certifications') return data.certifications.some(Boolean) && <section key={sectionId}><h2>{SECTION_LABELS[sectionId]}</h2><ul>{data.certifications.filter(Boolean).map((item, index) => <li key={index}>{item}</li>)}</ul></section>;
    if (['experience', 'projects', 'education'].includes(sectionId)) return data[sectionId].length > 0 && <section key={sectionId}><h2>{SECTION_LABELS[sectionId]}</h2>{data[sectionId].map((entry, index) => <div className="resume-entry" key={index}><h3>{[entry.title, entry.organization].filter(Boolean).join(' - ') || 'Add details'}</h3><p className="resume-meta">{[entry.start, entry.end].filter(Boolean).join(' - ')}{entry.location && ` | ${entry.location}`}</p>{entry.details && <ul>{entry.details.split('\n').filter(Boolean).map((line, lineIndex) => <li key={lineIndex}>{line.replace(/^[-*]\s*/, '')}</li>)}</ul>}</div>)}</section>;
    const optional = data.optional_sections.find(section => section.id === sectionId);
    return optional?.content.trim() && <section key={sectionId}><h2>{optional.title || 'Additional details'}</h2><ul>{optional.content.split('\n').filter(Boolean).map((line, index) => <li key={index}>{line}</li>)}</ul></section>;
  }

  return <>
    <Heading eyebrow="YOUR STORY, CLEARLY PRESENTED" title="Build a resume that feels like yours." action={<Badge><Check size={15} /> 10 ATS-friendly styles</Badge>}>
      Choose a layout, add the sections that matter, and arrange them in the order you want employers to read.
    </Heading>
    <Alert>{error}</Alert>
    {loading ? <Loading /> : <>
      <div className="builder-toolbar builder-workspace-toolbar">
        <Select label="Saved resumes" value={id || ''} onChange={event => navigate('/builder' + (event.target.value ? '/' + event.target.value : ''))} options={[{ value: '', label: 'Create a new resume' }, ...drafts.map(draft => ({ value: draft.id, label: draft.title }))]} />
        <div className="actions"><span className="small muted" role="status">{message}</span>{id && <Button variant="ghost" onClick={removeDraft} disabled={busy} aria-label="Delete resume"><Trash2 size={17} /></Button>}<Button variant="secondary" onClick={save} busy={busy}><Save size={17} /> Save</Button><Button onClick={exportPDF} busy={busy}><Download size={17} /> Download PDF</Button></div>
      </div>

      <section className="builder-template-section" aria-labelledby="template-heading">
        <div className="builder-section-title"><div><p className="eyebrow">01 / PICK A VISUAL STYLE</p><h2 id="template-heading">Ten readable starting points</h2></div><span className="muted small">Single-column, selectable text</span></div>
        <div className="builder-template-grid">{TEMPLATES.map(template => <button type="button" key={template.id} className={`builder-template ${data.template === template.id ? 'selected' : ''}`} onClick={() => change('template', template.id)} aria-pressed={data.template === template.id}>
          <span className={`builder-template-page ${template.id}`} aria-hidden="true"><i className="template-mark" />{Array.from({ length: template.marks }, (_, index) => <i className="template-line" key={index} />)}</span>
          <span className="builder-template-copy"><strong>{template.name}</strong><small>{template.note}</small></span>{data.template === template.id && <Check size={17} aria-label="Selected" />}
        </button>)}</div>
      </section>

      <div className="builder-workspace-grid">
        <div className="builder-workspace-form">
          <section className="card builder-identity">
            <p className="eyebrow">02 / YOUR DETAILS</p><h2>Start with the essentials</h2>
            <Field label="Resume title (private to your account)" value={data.title} maxLength={100} onChange={event => change('title', event.target.value)} />
            <div className="form-grid">{[['full_name', 'Full name'], ['role_name', 'Role name'], ['email', 'Email address'], ['phone', 'Phone number'], ['location', 'Location']].map(([key, label]) => <Field key={key} label={label} type={key === 'email' ? 'email' : 'text'} maxLength={200} value={data[key]} placeholder={key === 'role_name' ? 'e.g. Frontend Developer' : undefined} onChange={event => change(key, event.target.value)} />)}</div>
            <Field label="Portfolio, GitHub, or LinkedIn"><input value={data.links} maxLength={800} onChange={event => change('links', event.target.value)} placeholder="https://..." /></Field>
          </section>

          <section className="card builder-order-card">
            <div className="builder-section-title"><div><p className="eyebrow">03 / YOUR STORY ORDER</p><h2>Arrange your sections</h2></div><Badge>{data.section_order.length} sections</Badge></div>
            <p className="muted small">Use the arrows to move sections from top to bottom. This order is used in your live preview and downloaded PDF.</p>
            <ol className="builder-order-list">{data.section_order.map((sectionId, index) => <li key={sectionId}><span className="builder-order-number">{String(index + 1).padStart(2, '0')}</span><strong>{displayTitle(data, sectionId)}</strong><span className="builder-order-actions"><button type="button" className="icon-button" onClick={() => moveSection(sectionId, -1)} disabled={index === 0} aria-label={`Move ${displayTitle(data, sectionId)} up`} title="Move up"><ArrowUp size={17} /></button><button type="button" className="icon-button" onClick={() => moveSection(sectionId, 1)} disabled={index === data.section_order.length - 1} aria-label={`Move ${displayTitle(data, sectionId)} down`} title="Move down"><ArrowDown size={17} /></button></span></li>)}</ol>
            <div className="builder-add-section"><Select label="Add a section" value={newSection} onChange={event => setNewSection(event.target.value)} options={OPTIONAL_TYPES.map(type => ({ value: type.id, label: type.name }))} /><Button variant="secondary" onClick={addSection} disabled={data.optional_sections.length >= 20}><Plus size={16} /> Add section</Button></div>
          </section>

          {data.section_order.map((sectionId, index) => <section className="card builder-content-section" key={sectionId}>
            <div className="builder-section-title"><div><p className="eyebrow">SECTION {String(index + 1).padStart(2, '0')}</p><h2>{displayTitle(data, sectionId)}</h2></div>{data.optional_sections.some(section => section.id === sectionId) && <button type="button" className="icon-button builder-remove-section" onClick={() => removeSection(sectionId)} aria-label={`Remove ${displayTitle(data, sectionId)}`} title="Remove section"><Trash2 size={17} /></button>}</div>
            {renderEditor(sectionId)}
          </section>)}
        </div>

        <aside className="builder-preview-column"><div className="builder-preview-label"><span>LIVE RESUME PREVIEW</span><Badge>PDF may paginate</Badge></div>
          <article className={`builder-resume-paper ${data.template}`}>
            <header>
              <h1>{data.full_name || 'Your name'}</h1>
              {data.role_name && <p className="resume-role">{data.role_name}</p>}
              <div className="resume-contact">
                {data.email && <span><Mail size={13} aria-hidden="true" />{data.email}</span>}
                {data.phone && <span><Phone size={13} aria-hidden="true" />{data.phone}</span>}
                {data.location && <span><MapPin size={13} aria-hidden="true" />{data.location}</span>}
                {data.links && <span><Link2 size={13} aria-hidden="true" />{data.links}</span>}
              </div>
            </header>
            {data.section_order.map(renderPreviewSection)}
          </article>
          <p className="builder-preview-note">Content stays as selectable text. Use accurate details and standard section names for ATS readability.</p>
        </aside>
      </div>
    </>}
  </>;
}