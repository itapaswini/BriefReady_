export default function Header() {
  return (
    <header className="topbar">
      <a className="brand" href="#" aria-label="BriefReady home">
        <img src="/logo.svg" alt="" className="brand-mark" />
        <span>brief<span className="brand-light">ready</span></span>
      </a>
      <div className="topbar-right">
        <span className="status-dot" />
        <span className="topbar-label">AI brief analysis</span>
        <span className="topbar-divider" />
        <span className="topbar-caption">Turn uncertainty into clarity</span>
      </div>
    </header>
  );
}
