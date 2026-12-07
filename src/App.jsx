import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity, RotateCw, ArrowUpRight, BookOpen, Bot, Check, ChevronDown,
  FileText, FolderOpen, LayoutDashboard, LoaderCircle, LogIn, LogOut, MessageSquare,
  MoreHorizontal, Moon, Plus, Search, Send, Sparkles, Sun, Trash2, UserRoundPlus,
  Upload, X,
} from "lucide-react";
import { api, streamChat } from "./api.js";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const NAV = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "documents", label: "Documents", icon: FileText },
  { id: "chat", label: "Ask your library", icon: MessageSquare },
  { id: "collections", label: "Collections", icon: FolderOpen },
];

function formatSize(bytes = 0) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function timeAgo(value) {
  if (!value) return "Just now";
  const minutes = Math.max(1, Math.floor((Date.now() - new Date(value).getTime()) / 60000));
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} hr${hours === 1 ? "" : "s"} ago`;
  return new Date(value).toLocaleDateString();
}

function App() {
  const [page, setPage] = useState("overview");
  const [documents, setDocuments] = useState([]);
  const [collections, setCollections] = useState([]);
  const [health, setHealth] = useState(null);
  const [selectedCollection, setSelectedCollection] = useState("documents");
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [searchTerm, setSearchTerm] = useState("");
  const [theme, setTheme] = useState(() => window.localStorage.getItem("knowledge-desk-theme") || "light");
  const [account, setAccount] = useState(null);
  const [authMode, setAuthMode] = useState(null);
  const [savePrompt, setSavePrompt] = useState(false);
  const [showProfileMenu, setShowProfileMenu] = useState(false);

  const refresh = async () => {
    setLoading(true);
    try {
      const [documentResult, collectionResult, healthResult] = await Promise.all([
        api.documents(), api.collections(), api.health(),
      ]);
      setDocuments(documentResult.documents || []);
      setCollections(collectionResult || []);
      setHealth(healthResult);
      if (collectionResult?.length && !collectionResult.some((item) => item.name === selectedCollection)) {
        setSelectedCollection(collectionResult[0].name);
      }
      setError("");
    } catch (err) {
      setError(err.message || "Could not reach the API. Start the backend and try again.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    api.session().then((status) => { setAccount(status); return refresh(); }).catch((err) => setError(err.message || "Could not start a workspace"));
  }, []);
  useEffect(() => { window.localStorage.setItem("knowledge-desk-theme", theme); }, [theme]);
  useEffect(() => {
    if (!notice) return undefined;
    const timer = setTimeout(() => setNotice(""), 3600);
    return () => clearTimeout(timer);
  }, [notice]);

  const completed = documents.filter((item) => item.status === "completed");
  const totalChunks = completed.reduce((sum, item) => sum + item.chunk_count, 0);
  const filteredDocuments = useMemo(() => documents.filter((item) =>
    item.collection_name === selectedCollection && item.filename.toLowerCase().includes(searchTerm.toLowerCase())
  ), [documents, searchTerm, selectedCollection]);

  return (
    <div className="app-frame" data-theme={theme}>
      <aside className="sidebar">
        <a className="brand" href="#overview" onClick={() => setPage("overview")}>
          <span className="brand-mark"><BookOpen size={18} strokeWidth={2.1} /></span>
          <span className="brand-copy"><strong>Knowledge Desk</strong><small>YOUR DOCUMENT WORKSPACE</small></span>
        </a>
        <div className="side-section-label">WORKSPACE</div>
        <nav className="nav-list">
          {NAV.map(({ id, label, icon: Icon }) => (
            <button key={id} className={`nav-link ${page === id ? "active" : ""}`} onClick={() => setPage(id)}>
              <Icon size={17} strokeWidth={1.8} /><span>{label}</span>
              {id === "documents" && documents.length > 0 && <span className="nav-count">{documents.length}</span>}
            </button>
          ))}
        </nav>
        <div className="side-divider" />
        <div className="collection-heading"><span className="side-section-label">COLLECTIONS</span><button className="icon-button tiny" onClick={() => setPage("collections")} title="Add a collection"><Plus size={15} /></button></div>
        <div className="collection-nav">
          {collections.slice(0, 5).map((collection, index) => (
            <button key={collection.name} className={`collection-link ${selectedCollection === collection.name ? "chosen" : ""}`} onClick={() => { setSelectedCollection(collection.name); setPage("chat"); }}>
              <span className={`collection-dot dot-${index % 4}`} />{collection.name}<span className="collection-size">{collection.points_count}</span>
            </button>
          ))}
          {!collections.length && <span className="empty-small">Collections appear here</span>}
        </div>
        <div className="sidebar-bottom">
          <div className="profile"><div className="avatar">{account?.authenticated ? account.username.slice(0, 2).toUpperCase() : "G"}</div><div className="profile-copy"><b>{account?.authenticated ? account.username : "Guest workspace"}</b><span>{account?.authenticated ? "Account workspace" : "Saved in this browser"}</span></div><button className="icon-button tiny" title="Account options" aria-label="Account options" aria-expanded={showProfileMenu} onClick={() => setShowProfileMenu((open) => !open)}><MoreHorizontal size={17} /></button>{showProfileMenu && <div className="profile-menu">{account?.authenticated ? <button onClick={async () => { try { const status = await api.logout(); setAccount(status); setSavePrompt(false); setShowProfileMenu(false); await refresh(); } catch (err) { setError(err.message || "Could not sign out"); } }}><LogOut size={14} /> Sign out</button> : <><button onClick={() => { setAuthMode("login"); setShowProfileMenu(false); }}><LogIn size={14} /> Sign in</button><button onClick={() => { setAuthMode("register"); setShowProfileMenu(false); }}><UserRoundPlus size={14} /> Create account</button></>}<button onClick={() => { setTheme((current) => current === "dark" ? "light" : "dark"); setShowProfileMenu(false); }}>{theme === "dark" ? <Sun size={14} /> : <Moon size={14} />} Switch to {theme === "dark" ? "light" : "dark"} mode</button></div>}</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumbs"><span>Workspace</span><span className="crumb-slash">/</span><strong>{NAV.find((item) => item.id === page)?.label || "Overview"}</strong></div>
          <div className="topbar-right"><span className={`api-indicator ${health?.status === "ok" ? "online" : ""}`}><i />{health?.status === "ok" ? "All systems operational" : health ? "Service needs attention" : "Connecting"}</span>{!account?.authenticated && <button className={`account-button ${savePrompt || documents.length ? "save-workspace-button" : ""}`} onClick={() => setAuthMode(savePrompt || documents.length ? "register" : "login")}>{savePrompt || documents.length ? "Save workspace" : "Sign in"}</button>}<button className="theme-toggle" type="button" role="switch" aria-checked={theme === "dark"} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`} title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`} onClick={() => setTheme((current) => current === "dark" ? "light" : "dark")}><span>{theme === "dark" ? <Moon size={14} /> : <Sun size={14} />}</span><i /></button><button className="icon-button top-refresh" onClick={refresh} title="Refresh"><Activity size={17} /></button></div>
        </header>

        <div className="content-wrap">
          {error && <div className="alert alert-error"><span>{error}</span><button className="icon-button tiny" onClick={() => setError("")}><X size={15} /></button></div>}
          {page === "overview" && <Overview documents={documents} completed={completed} totalChunks={totalChunks} collections={collections} loading={loading} setPage={setPage} />}
          {page === "documents" && <Documents documents={filteredDocuments} searchTerm={searchTerm} setSearchTerm={setSearchTerm} selectedCollection={selectedCollection} setSelectedCollection={setSelectedCollection} collections={collections} onRefresh={refresh} onNotice={setNotice} onAccountPrompt={() => setSavePrompt(true)} />}
          {page === "chat" && <Chat key={account?.username || "guest"} selectedCollection={selectedCollection} collections={collections} setSelectedCollection={setSelectedCollection} />}
          {page === "collections" && <Collections collections={collections} onRefresh={refresh} onNotice={setNotice} selectedCollection={selectedCollection} setSelectedCollection={setSelectedCollection} />}
        </div>
      </main>
      {notice && <div className="toast"><span className="toast-check"><Check size={14} /></span>{notice}<button className="icon-button tiny" onClick={() => setNotice("")}><X size={14} /></button></div>}
      {authMode && <AuthDialog mode={authMode} setMode={setAuthMode} onClose={() => setAuthMode(null)} onAuthenticated={async (status) => { setAccount(status); setSavePrompt(false); setAuthMode(null); await refresh(); }} />}
    </div>
  );
}

function PageHeading({ eyebrow, title, subtitle, action }) {
  return <div className="page-heading"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div>{action}</div>;
}

function AuthDialog({ mode, setMode, onClose, onAuthenticated }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const registering = mode === "register";
  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const status = registering ? await api.register(username.trim(), password) : await api.login(username.trim(), password);
      await onAuthenticated(status);
    } catch (err) {
      setError(err.message || "Could not save your account");
    } finally {
      setBusy(false);
    }
  };
  return <div className="auth-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
    <section className="auth-card" role="dialog" aria-modal="true" aria-labelledby="auth-title">
      <button className="icon-button auth-close" onClick={onClose} aria-label="Close"><X size={17} /></button>
      <span className="auth-mark"><BookOpen size={19} /></span>
      <h2 id="auth-title">{registering ? "Save your workspace" : "Welcome back"}</h2>
      <p>{registering ? "Create an account to return to this workspace on another device." : "Sign in to open your saved workspace."}</p>
      <form onSubmit={submit}>
        <label>Username<input autoComplete="username" minLength={3} maxLength={32} pattern="[A-Za-z0-9_.-]+" value={username} onChange={(event) => setUsername(event.target.value)} required /></label>
        <label>Password<input type="password" autoComplete={registering ? "new-password" : "current-password"} minLength={10} maxLength={128} value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
        {registering && <small>Use at least 10 characters for your password.</small>}
        {error && <div className="auth-error">{error}</div>}
        <button className="button button-primary auth-submit" disabled={busy}>{busy ? <LoaderCircle className="spin" size={15} /> : null}{registering ? "Create account" : "Sign in"}</button>
      </form>
      <div className="auth-switch">{registering ? "Already have an account?" : "New here?"}<button onClick={() => { setError(""); setMode(registering ? "login" : "register"); }}>{registering ? "Sign in" : "Create an account"}</button></div>
    </section>
  </div>;
}

function Overview({ documents, completed, totalChunks, collections, loading, setPage }) {
  const recent = documents.slice(0, 5);
  return <>
    <PageHeading eyebrow="YOUR KNOWLEDGE BASE" title="Good to see you." subtitle="Bring your documents together and get useful answers from what you already know." action={<button className="button button-primary" onClick={() => setPage("documents")}><Upload size={16} /> Add documents</button>} />
    <div className="welcome-panel"><div className="welcome-copy"><div className="welcome-tag"><Sparkles size={14} /> DOCUMENT INTELLIGENCE</div><h2>Your files, ready to<br />answer back.</h2><p>Upload the material you work with. Ask in plain language. Get answers grounded in your own sources.</p><button className="button button-light" onClick={() => setPage("chat")}>Start a conversation <ArrowUpRight size={15} /></button></div><div className="welcome-art" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="art-card art-card-back"><FileText size={18} /><span /><span className="short" /></div><div className="art-card art-card-front"><div className="art-icon"><BookOpen size={23} /></div><div className="art-lines"><span /><span /><span className="short" /></div><div className="art-spark"><Sparkles size={15} /></div></div><div className="art-float float-a"><span className="float-dot" /> Context found</div><div className="art-float float-b"><MessageSquare size={14} /> Answer ready</div></div></div>
    <div className="section-title-row"><div><h2 className="section-title">Workspace at a glance</h2><p className="section-subtitle">A quick look at what is indexed and ready to use.</p></div><span className="live-label"><i /> LIVE</span></div>
    <div className="stats-grid"><StatCard label="Indexed documents" value={loading ? "—" : completed.length} detail={`${documents.filter((doc) => doc.status === "processing").length} currently processing`} icon={FileText} tone="violet" /><StatCard label="Searchable chunks" value={loading ? "—" : totalChunks.toLocaleString()} detail="Passages ready for retrieval" icon={Search} tone="blue" /><StatCard label="Collections" value={loading ? "—" : collections.length} detail="Separate spaces for your files" icon={FolderOpen} tone="amber" /></div>
    <div className="overview-bottom"><section className="surface recent-card"><div className="surface-heading"><div><h2>Recently added</h2><p>Your latest documents</p></div><button className="text-button" onClick={() => setPage("documents")}>View all <ArrowUpRight size={14} /></button></div>{recent.length ? <div className="recent-list">{recent.map((doc) => <DocumentRow key={doc.id} document={doc} compact />)}</div> : <EmptyState icon={FileText} title="Nothing here yet" text="Upload your first document to start building your library." action={<button className="button button-soft" onClick={() => setPage("documents")}><Plus size={15} /> Add a document</button>} />}</section></div>
  </>;
}

function StatCard({ label, value, detail, icon: Icon, tone }) {
  return <div className="stat-card"><div className={`stat-icon ${tone}`}><Icon size={18} /></div><div className="stat-label">{label}</div><div className="stat-value">{value}</div><div className="stat-detail">{detail}</div></div>;
}

function Documents({ documents, searchTerm, setSearchTerm, selectedCollection, setSelectedCollection, collections, onRefresh, onNotice, onAccountPrompt }) {
  const [busy, setBusy] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [uploadCollection, setUploadCollection] = useState(selectedCollection);
  const inputRef = useRef(null);
  useEffect(() => setUploadCollection(selectedCollection), [selectedCollection]);
  const upload = async (files) => {
    if (!files?.length) return;
    setBusy(true);
    try {
      const result = await api.upload(Array.from(files), uploadCollection);
      const indexed = result.filter((item) => item.status === "completed").length;
      const failed = result.filter((item) => item.status === "failed").length;
      onNotice(`Indexed ${indexed} document${indexed === 1 ? "" : "s"}${failed ? ` · ${failed} need attention` : ""}`);
      await onRefresh();
      if (indexed > 0) onAccountPrompt();
    } catch (error) {
      onNotice(error.message || "Upload failed");
      await onRefresh();
    } finally {
      setBusy(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  };
  const remove = async (document) => {
    if (!window.confirm(`Remove “${document.filename}” and its indexed chunks?`)) return;
    try { await api.removeDocument(document.id); onNotice("Document removed"); await onRefresh(); }
    catch (error) { onNotice(error.message || "Could not remove document"); }
  };
  const retry = async (document) => {
    try { await api.retryDocument(document.id); onNotice("Indexing completed"); await onRefresh(); }
    catch (error) { onNotice(error.message || "Retry failed"); await onRefresh(); }
  };
  return <>
    <PageHeading eyebrow="YOUR LIBRARY" title="Documents" subtitle="Add, organize, and keep track of the files behind your answers." action={<div className="upload-actions"><label className="upload-destination"><span>Upload to</span><select aria-label="Collection for uploaded files" value={uploadCollection} onChange={(event) => setUploadCollection(event.target.value)}>{collections.map((item) => <option key={item.name} value={item.name}>{item.name}</option>)}</select><ChevronDown size={14} /></label><button className="button button-primary" onClick={() => inputRef.current?.click()}><Upload size={16} /> Upload files</button></div>} />
    <div className={`drop-zone ${dragging ? "dragging" : ""} ${busy ? "uploading" : ""}`} onDragOver={(event) => { event.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); upload(event.dataTransfer.files); }} onClick={() => !busy && inputRef.current?.click()} role="button" tabIndex={0} onKeyDown={(event) => event.key === "Enter" && inputRef.current?.click()}>
      <input ref={inputRef} type="file" multiple accept=".pdf,.docx,.pptx,.xlsx,.csv,.txt,.md,.markdown,.json,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp" onChange={(event) => upload(event.target.files)} hidden />
      <div className="upload-icon">{busy ? <LoaderCircle className="spin" size={22} /> : <Upload size={21} />}</div><div className="drop-title">{busy ? "Indexing your documents…" : "Drop files here, or browse"}</div><div className="drop-help">PDF, Word, PowerPoint, Excel, CSV, Markdown, text, and images · Up to 50 MB each</div>
    </div>
    <div className="document-toolbar"><div className="table-title"><h2>{selectedCollection} documents <span className="pill-count">{documents.length}</span></h2><p>Files and indexing status in this collection</p></div><div className="toolbar-controls"><label className="search-box"><Search size={15} /><input placeholder="Search documents" value={searchTerm} onChange={(event) => setSearchTerm(event.target.value)} /><kbd>⌘ K</kbd></label><label className="select-wrap"><span className="sr-only">Filter documents by collection</span><select value={selectedCollection} onChange={(event) => setSelectedCollection(event.target.value)}>{collections.map((item) => <option key={item.name} value={item.name}>{item.name}</option>)}</select><ChevronDown size={14} /></label></div></div>
    <div className="surface document-table"><div className="table-header"><span>DOCUMENT</span><span>COLLECTION</span><span>STATUS</span><span>CHUNKS</span><span>ADDED</span><span /></div>{documents.length ? documents.map((doc) => <DocumentRow key={doc.id} document={doc} onRemove={remove} onRetry={retry} />) : <EmptyState icon={FolderOpen} title={searchTerm ? "No matches found" : "No documents in this collection"} text={searchTerm ? "Try another filename." : "Upload a document to this collection and it will appear here."} />}</div>
  </>;
}

function DocumentRow({ document, compact = false, onRemove, onRetry }) {
  const extension = (document.file_type || "file").toUpperCase();
  const status = document.status || "processing";
  return <div className={`document-row ${compact ? "compact-row" : ""}`}><div className="doc-primary"><span className={`file-icon file-${extension.toLowerCase()}`}><FileText size={17} /></span><span className="doc-info"><b title={document.filename}>{document.filename}</b><small>{extension} <span>·</span> {formatSize(document.file_size)}{status === "failed" && document.error_message ? ` · ${document.error_message}` : ""}</small></span></div>{!compact && <span className="doc-collection"><span className="collection-dot dot-0" />{document.collection_name}</span>}<span className={`status-badge status-${status}`}><i />{status === "completed" ? "Indexed" : status === "failed" ? "Needs attention" : "Processing"}</span><span className="doc-chunks">{document.chunk_count || "—"}</span><span className="doc-time">{timeAgo(document.created_at)}</span>{!compact && <div className="row-actions">{status === "failed" && <button className="icon-button row-action" onClick={() => onRetry?.(document)} title="Retry indexing"><RotateCw size={15} /></button>}<button className="icon-button row-action" onClick={() => onRemove?.(document)} title="Remove document"><Trash2 size={15} /></button></div>}</div>;
}

function EmptyState({ icon: Icon, title, text, action }) {
  return <div className="empty-state"><span className="empty-icon"><Icon size={21} /></span><h3>{title}</h3><p>{text}</p>{action}</div>;
}

function Collections({ collections, onRefresh, onNotice, selectedCollection, setSelectedCollection }) {
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const create = async (event) => {
    event.preventDefault();
    const cleanName = name.trim().toLowerCase().replace(/\s+/g, "-");
    if (!cleanName) return;
    setBusy(true);
    try { await api.createCollection(cleanName); setName(""); onNotice("Collection created"); await onRefresh(); }
    catch (error) { onNotice(error.message || "Could not create collection"); }
    finally { setBusy(false); }
  };
  const remove = async (collection) => {
    if (!window.confirm(`Delete the “${collection.name}” collection and all of its indexed chunks?`)) return;
    try { await api.removeCollection(collection.name); if (selectedCollection === collection.name) setSelectedCollection("documents"); onNotice("Collection deleted"); await onRefresh(); }
    catch (error) { onNotice(error.message || "Could not delete collection"); }
  };
  return <>
    <PageHeading eyebrow="ORGANIZE YOUR LIBRARY" title="Collections" subtitle="Keep different projects and topics in their own searchable spaces." />
    <section className="surface create-collection-card"><div className="create-copy"><span className="create-icon"><FolderOpen size={19} /></span><div><h2>Create a collection</h2><p>Give a group of related documents a dedicated space.</p></div></div><form onSubmit={create} className="create-form"><input value={name} onChange={(event) => setName(event.target.value)} placeholder="e.g. product-research" pattern="[a-zA-Z0-9_-]+" minLength={2} maxLength={128} required /><button className="button button-primary" disabled={busy}>{busy ? <LoaderCircle className="spin" size={15} /> : <Plus size={16} />} Create</button></form></section>
    <div className="section-title-row collection-section-title"><div><h2 className="section-title">Your collections</h2><p className="section-subtitle">Choose a collection when uploading or chatting.</p></div><span className="pill-count">{collections.length} total</span></div>
    <div className="collection-grid">{collections.map((collection, index) => <article className="surface collection-card" key={collection.name}><div className={`collection-card-icon tone-${index % 4}`}><FolderOpen size={19} /></div><button className="icon-button collection-menu" onClick={() => remove(collection)} title="Delete collection"><Trash2 size={15} /></button><h3>{collection.name}</h3><p>{collection.points_count.toLocaleString()} indexed passages</p><div className="collection-card-bottom"><span className={`collection-health ${collection.status.toLowerCase().includes("green") ? "" : ""}`}><i /> Ready to search</span><button className="text-button" onClick={() => { setSelectedCollection(collection.name); }}><span>{selectedCollection === collection.name ? "Selected" : "Use collection"}</span><ArrowUpRight size={14} /></button></div></article>)}</div>
    {!collections.length && <div className="surface"><EmptyState icon={FolderOpen} title="No collections yet" text="Create a collection to group your documents by topic or project." /></div>}
  </>;
}

function Chat({ selectedCollection, collections, setSelectedCollection }) {
  const [messages, setMessages] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const scrollRef = useRef(null);
  const inputRef = useRef(null);
  const abortRef = useRef(null);

  useEffect(() => { api.conversations().then(setConversations).catch(() => {}); }, []);
  useEffect(() => { scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" }); }, [messages]);
  useEffect(() => () => abortRef.current?.abort(), []);
  const collectionRef = useRef(selectedCollection);
  useEffect(() => {
    if (collectionRef.current === selectedCollection) return;
    collectionRef.current = selectedCollection;
    abortRef.current?.abort();
    setConversationId(null);
    setMessages([]);
    setError("");
    setBusy(false);
  }, [selectedCollection]);

  const scopedConversations = conversations.filter((item) => item.collection_name === selectedCollection);

  const newChat = () => { abortRef.current?.abort(); setConversationId(null); setMessages([]); setError(""); setBusy(false); inputRef.current?.focus(); };
  const deleteConversation = async (conversation) => {
    if (!window.confirm(`Delete “${conversation.title}” and all its messages?`)) return;
    if (conversationId === conversation.id) { abortRef.current?.abort(); setBusy(false); }
    try {
      await api.removeConversation(conversation.id);
      setConversations((current) => current.filter((item) => item.id !== conversation.id));
      if (conversationId === conversation.id) newChat();
    } catch (err) { setError(err.message || "Could not delete this conversation"); }
  };
  const openChat = async (id) => {
    try { const rows = await api.messages(id); setConversationId(id); setMessages(rows.map((item) => ({ ...item, sources: [] }))); setError(""); }
    catch (err) { setError(err.message); }
  };

  const send = async (value = question) => {
    const query = value.trim();
    if (!query || busy) return;
    setQuestion(""); setError(""); setBusy(true);
    setMessages((current) => [...current, { role: "user", content: query }, { role: "assistant", content: "", sources: [], pending: true }]);
    abortRef.current = new AbortController();
    let activeConversation = conversationId;
    try {
      await streamChat({ query, collectionName: selectedCollection, conversationId, signal: abortRef.current.signal, onEvent: (event) => {
        if (event.type === "conversation") { activeConversation = event.conversation_id; setConversationId(activeConversation); }
        if (event.type === "token") setMessages((current) => current.map((message, index) => index === current.length - 1 ? { ...message, content: message.content + event.content, pending: false } : message));
        if (event.type === "replace") setMessages((current) => current.map((message, index) => index === current.length - 1 ? { ...message, content: event.content, pending: false } : message));
        if (event.type === "sources") setMessages((current) => current.map((message, index) => index === current.length - 1 ? { ...message, sources: event.sources || [] } : message));
        if (event.type === "error") throw new Error(event.message);
      } });
      setMessages((current) => current.map((message, index) => index === current.length - 1 ? { ...message, pending: false } : message));
      if (!conversationId && activeConversation) {
        setConversations((current) => [{ id: activeConversation, title: query.slice(0, 80), collection_name: selectedCollection }, ...current]);
      }
    } catch (err) {
      if (err.name !== "AbortError") setError(err.message || "The answer could not be generated");
      setMessages((current) => current.map((message, index) => index === current.length - 1 ? { ...message, pending: false } : message));
    } finally { setBusy(false); }
  };

  return <>
    <PageHeading eyebrow="DOCUMENT GROUNDED CHAT" title="Ask your library" subtitle="Answers are built from your indexed documents and include source passages." action={<button className="button button-primary" onClick={newChat}><Plus size={16} /> New chat</button>} />
    <div className="chat-layout"><aside className="chat-history surface"><div className="chat-history-head"><span>RECENT CHATS · {selectedCollection}</span><button className="icon-button tiny" onClick={newChat} title="New chat"><Plus size={15} /></button></div><button className={`history-item ${!conversationId ? "history-active" : ""}`} onClick={newChat}><MessageSquare size={15} /><span>New conversation</span></button>{scopedConversations.map((item) => <div className={`history-row ${conversationId === item.id ? "history-active" : ""}`} key={item.id}><button className="history-item" onClick={() => openChat(item.id)}><MessageSquare size={15} /><span>{item.title}</span></button><button className="history-delete" type="button" title={`Delete ${item.title}`} aria-label={`Delete ${item.title}`} onClick={() => deleteConversation(item)}><Trash2 size={14} /></button></div>)}{!scopedConversations.length && <p className="history-empty">No conversations in this collection yet.</p>}</aside>
      <section className="chat-main surface"><div className="chat-toolbar"><div className="chat-scope"><span className="scope-dot" /><span>Searching in</span><label><FolderOpen size={14} /><select value={selectedCollection} onChange={(event) => { setSelectedCollection(event.target.value); setConversationId(null); setMessages([]); }}><option value="documents">documents</option>{collections.filter((item) => item.name !== "documents").map((item) => <option key={item.name} value={item.name}>{item.name}</option>)}</select><ChevronDown size={13} /></label></div><button className="icon-button tiny" title="Chat options"><MoreHorizontal size={17} /></button></div>
        <div className={`chat-scroll ${messages.length ? "has-messages" : ""}`} ref={scrollRef}>{!messages.length ? <div className="chat-welcome"><div className="chat-orb"><Bot size={25} /></div><h2>What would you like to know?</h2><p>Ask a question and I’ll look for the answer across <b>{selectedCollection}</b>.</p><div className="suggestion-list"><button onClick={() => send("Give me an overview of these documents")}>Give me an overview of these documents <ArrowUpRight size={14} /></button><button onClick={() => send("What are the main themes across these files?")}>What are the main themes across these files? <ArrowUpRight size={14} /></button><button onClick={() => send("Find key dates, figures, or decisions")}>Find key dates, figures, or decisions <ArrowUpRight size={14} /></button></div></div> : <div className="message-list">{messages.map((message, index) => <div className={`message message-${message.role}`} key={`${index}-${message.role}`}><div className={`message-avatar ${message.role}`} >{message.role === "assistant" ? <Sparkles size={15} /> : "Y"}</div><div className="message-body"><div className="message-author">{message.role === "assistant" ? "Knowledge Desk" : "You"}</div><div className={`message-text ${message.role === "assistant" ? "message-markdown" : ""}`}>{message.content ? message.role === "assistant" ? <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown> : message.content : message.pending ? <span className="thinking"><i /><i /><i /> Finding relevant passages</span> : ""}</div>{message.sources?.length > 0 && <div className="source-list"><div className="source-label"><BookOpen size={13} /> SOURCES</div>{message.sources.map((source, sourceIndex) => <details className="source-item" key={`${source.document_id}-${source.chunk_index}`}><summary><span className="source-number">{sourceIndex + 1}</span><span>{source.filename}</span><span className="source-score">{Math.round(source.score * 100)}%</span><ChevronDown size={13} /></summary><p>{source.text}</p></details>)}</div>}</div></div>)}</div>}</div>
        <div className="chat-compose-wrap">{error && <div className="chat-error">{error}</div>}<form className="chat-compose" onSubmit={(event) => { event.preventDefault(); send(); }}><textarea ref={inputRef} value={question} onChange={(event) => setQuestion(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); send(); } }} placeholder="Ask a question about your documents…" rows={2} disabled={busy} /><div className="compose-bottom"><span><Sparkles size={13} /> Gemini · answers grounded in your library</span><button className="send-button" type="submit" disabled={!question.trim() || busy} aria-label="Send question">{busy ? <LoaderCircle className="spin" size={17} /> : <Send size={16} />}</button></div></form><div className="compose-note">AI can make mistakes. Check important details against the source documents.</div></div>
      </section></div>
  </>;
}

export default App;
