import { 
    LayoutDashboard, 
    BrainCircuit, 
    ClipboardList, 
    Boxes, 
    Activity, 
    Fingerprint, 
    FileText, 
    BarChart3, 
    BookOpen, 
    Database, 
    Network, 
    ShieldAlert, 
    Settings 
} from 'lucide-react';

const Sidebar = ({ currentSection, onNavigate, userRole, isActive, onOpenCopilot, isCopilotOpen }) => {
    return (
        <aside className={`sidebar ${isActive ? 'active' : ''}`} id="sidebar">
            <div className="brand" style={{ cursor: "pointer" }} onClick={(e) => { e.preventDefault(); onNavigate('overview'); }}>
                <div className="brand-logo" style={{ color: "#10b981" }}>
                    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" xmlns="http://www.w3.org/2000/svg" style={{ display: "block" }}>
                        <path d="M14 4L20 10M20 14L14 20M10 20L4 14M4 10L10 4" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round"/>
                        <circle cx="12" cy="12" r="2" fill="currentColor"/>
                    </svg>
                </div>
                <div className="brand-text">
                    <span className="brand-name">QualityIQ</span>
                </div>
            </div>

            <nav className="nav">
                {/* PRIMARY NAVIGATION */}
                <div className="nav-group">
                    <button 
                        className={`nav-item ${currentSection === 'overview' ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); onNavigate('overview'); }}
                    >
                        <span className="nav-icon">
                            <LayoutDashboard size={15} />
                        </span>
                        <span className="nav-item-label">Dashboard</span>
                    </button>
                    
                    <button 
                        className={`nav-item nav-item-ai ${isCopilotOpen ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); if (onOpenCopilot) onOpenCopilot(); }}
                    >
                        <span className="nav-icon nav-icon-ai">
                            <BrainCircuit size={16} strokeWidth={2.2} />
                        </span>
                        <div className="nav-item-ai-content">
                            <span className="nav-item-label">Root Cause AI</span>
                            <span className="nav-item-sublabel">Engineering Intelligence</span>
                        </div>
                    </button>
                </div>

                <hr className="nav-divider" />

                {/* INVESTIGATION WORKSPACE */}
                <div className="nav-group">
                    <span className="nav-section-header">Investigation Workspace</span>
                    
                    <button 
                        className={`nav-item ${currentSection === 'kanban' ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); onNavigate('kanban'); }}
                    >
                        <span className="nav-icon">
                            <ClipboardList size={15} />
                        </span>
                        <span className="nav-item-label">Investigations</span>
                    </button>
                    
                    <button 
                        className={`nav-item ${currentSection === 'clusters' ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); onNavigate('clusters'); }}
                    >
                        <span className="nav-icon">
                            <Boxes size={15} />
                        </span>
                        <span className="nav-item-label">Defect Clusters</span>
                    </button>
                    
                    <button 
                        className={`nav-item ${currentSection === 'alerts' ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); onNavigate('alerts'); }}
                    >
                        <span className="nav-icon">
                            <Activity size={15} />
                        </span>
                        <span className="nav-item-label">Anomaly Detection</span>
                    </button>
                    
                    <button 
                        className={`nav-item ${currentSection === 'predictor' ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); onNavigate('predictor'); }}
                    >
                        <span className="nav-icon">
                            <Fingerprint size={15} />
                        </span>
                        <span className="nav-item-label">Failure Patterns</span>
                    </button>
                </div>

                <hr className="nav-divider" />

                {/* ANALYSIS & REPORTING */}
                <div className="nav-group">
                    <span className="nav-section-header">Analysis & Reporting</span>
                    
                    <button 
                        className={`nav-item ${currentSection === 'rca' ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); onNavigate('rca'); }}
                    >
                        <span className="nav-icon">
                            <FileText size={15} />
                        </span>
                        <span className="nav-item-label">Root Cause Reports</span>
                    </button>
                    
                    <button 
                        className={`nav-item ${currentSection === 'crm' ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); onNavigate('crm'); }}
                    >
                        <span className="nav-icon">
                            <BarChart3 size={15} />
                        </span>
                        <span className="nav-item-label">Trend Analysis</span>
                    </button>
                    
                    <button 
                        className={`nav-item ${currentSection === 'user-reports' ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); onNavigate('user-reports'); }}
                    >
                        <span className="nav-icon">
                            <BookOpen size={15} />
                        </span>
                        <span className="nav-item-label">Knowledge Base</span>
                    </button>
                </div>

                <hr className="nav-divider" />

                {/* DATA MANAGEMENT */}
                <div className="nav-group">
                    <span className="nav-section-header">Data Management</span>
                    
                    <button 
                        className={`nav-item ${currentSection === 'datatables' ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); onNavigate('datatables'); }}
                    >
                        <span className="nav-icon">
                            <Database size={15} />
                        </span>
                        <span className="nav-item-label">Datasets</span>
                    </button>
                    
                    <button 
                        className={`nav-item ${currentSection === 'connect' ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); onNavigate('connect'); }}
                    >
                        <span className="nav-icon">
                            <Network size={15} />
                        </span>
                        <span className="nav-item-label">Complaint Sources</span>
                    </button>
                    
                    <button 
                        className={`nav-item ${currentSection === 'wizard' ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); onNavigate('wizard'); }}
                    >
                        <span className="nav-icon">
                            <ShieldAlert size={15} />
                        </span>
                        <span className="nav-item-label">Warranty Claims</span>
                    </button>
                </div>

                <hr className="nav-divider" />

                {/* SETTINGS */}
                <div className="nav-group">
                    <button 
                        className={`nav-item ${currentSection === 'account-settings' ? 'active' : ''}`}
                        onClick={(e) => { e.preventDefault(); onNavigate('account-settings'); }}
                    >
                        <span className="nav-icon">
                            <Settings size={15} />
                        </span>
                        <span className="nav-item-label">Settings</span>
                    </button>
                </div>
            </nav>

            <div className="recent-investigations-section">
                <div className="recent-investigations-header">
                    <h4 className="recent-investigations-title">Recent Investigations</h4>
                    <span className="recent-investigations-subtitle">Continue where you left off</span>
                </div>
                
                <div className="recent-investigations-list">
                    <button 
                        className="recent-investigation-item" 
                        onClick={(e) => {
                            e.preventDefault();
                            if (onNavigate) onNavigate('rca');
                            if (onOpenCopilot) onOpenCopilot();
                        }}
                    >
                        <div className="recent-investigation-main">
                            <span className="recent-investigation-dot status-critical"></span>
                            <span className="recent-investigation-name">Compressor Failure Spike</span>
                        </div>
                        <div className="recent-investigation-meta">
                            <span>South Region</span>
                            <span className="meta-separator">•</span>
                            <span>Critical</span>
                        </div>
                    </button>
                    
                    <button 
                        className="recent-investigation-item" 
                        onClick={(e) => {
                            e.preventDefault();
                            if (onNavigate) onNavigate('rca');
                            if (onOpenCopilot) onOpenCopilot();
                        }}
                    >
                        <div className="recent-investigation-main">
                            <span className="recent-investigation-dot status-investigating"></span>
                            <span className="recent-investigation-name">Battery Overheating Pattern</span>
                        </div>
                        <div className="recent-investigation-meta">
                            <span>Plant B-204</span>
                            <span className="meta-separator">•</span>
                            <span>Investigating</span>
                        </div>
                    </button>
                    
                    <button 
                        className="recent-investigation-item" 
                        onClick={(e) => {
                            e.preventDefault();
                            if (onNavigate) onNavigate('rca');
                            if (onOpenCopilot) onOpenCopilot();
                        }}
                    >
                        <div className="recent-investigation-main">
                            <span className="recent-investigation-dot status-resolved"></span>
                            <span className="recent-investigation-name">Motor Vibration Cluster</span>
                        </div>
                        <div className="recent-investigation-meta">
                            <span>Supplier Group C</span>
                            <span className="meta-separator">•</span>
                            <span>Resolved</span>
                        </div>
                    </button>
                </div>
                
                <a 
                    href="#" 
                    className="recent-investigations-footer-link" 
                    onClick={(e) => { 
                        e.preventDefault(); 
                        if (onNavigate) onNavigate('rca'); 
                    }}
                >
                    View All Investigations <span className="arrow">→</span>
                </a>
            </div>
        </aside>
    );
};

export default Sidebar;
