import { Fragment } from 'react';

const breadcrumbsMap = {
    overview: ["Dashboards", "Default"],
    crm: ["Dashboards", "CRM"],
    profile: ["Pages", "Profile", "Overview"],
    "profile-projects": ["Pages", "Profile", "All Projects"],
    "new-user": ["Pages", "Users", "New User"],
    "user-reports": ["Pages", "Users", "Reports"],
    "account-settings": ["Pages", "Account", "Settings"],
    billing: ["Pages", "Account", "Billing"],
    invoice: ["Pages", "Account", "Invoice"],
    "projects-general": ["Pages", "Projects", "General"],
    timeline: ["Pages", "Projects", "Timeline"],
    "new-project": ["Pages", "Projects", "New Project"],
    pricing: ["Pages", "Pricing"],
    rtl: ["Pages", "RTL"],
    widgets: ["Pages", "Widgets"],
    charts: ["Pages", "Charts"],
    alerts: ["Pages", "Anomaly Alerts"],
    clusters: ["Pages", "Issue Clusters"],
    predictor: ["Pages", "Severity Predictor"],
    rca: ["Pages", "Root Cause Analysis"],
    connect: ["Pages", "Data Connect"],
    notifications: ["Pages", "Notifications"],
    kanban: ["Applications", "Kanban"],
    wizard: ["Applications", "Wizard"],
    datatables: ["Applications", "DataTables"],
    calendar: ["Applications", "Calendar"],
    "signin-basic": ["Authentication", "Sign In", "Basic"],
    "signin-cover": ["Authentication", "Sign In", "Cover"],
    "signin-illustration": ["Authentication", "Sign In", "Illustration"],
    "signup-basic": ["Authentication", "Sign Up", "Basic"],
    "signup-cover": ["Authentication", "Sign Up", "Cover"],
    "signup-illustration": ["Authentication", "Sign Up", "Illustration"],
    "reset-password": ["Authentication", "Reset Password"]
};

const Topbar = ({ currentSection, onNavigate, onMenuToggle, searchQuery, onSearchChange }) => {
    // Get breadcrumbs path
    const path = breadcrumbsMap[currentSection] || ["Dashboards", "Default"];

    const handleSignAction = () => {
        onNavigate('signin-basic');
    };

    return (
        <header className="topbar">
            <div className="topbar-left">
                <nav className="topbar-breadcrumb" id="topbar-breadcrumbs">
                    <i className="fas fa-house"></i>
                    {path.map((crumb, idx) => (
                        <Fragment key={idx}>
                            <span>/</span>
                            <span className={idx === path.length - 1 ? 'bc-current' : ''}>{crumb}</span>
                        </Fragment>
                    ))}
                </nav>
                <strong className="topbar-title">{path[path.length - 1]}</strong>
            </div>
            <button className="menu-toggle" id="menuToggle" type="button" aria-label="Open navigation" onClick={onMenuToggle}>
                <i className="fas fa-bars"></i>
            </button>
            <div className="topbar-search">
                <i className="fas fa-search"></i>
                <input 
                    type="search" 
                    placeholder="Type here..." 
                    aria-label="Search tickets" 
                    value={searchQuery || ''}
                    onChange={(e) => {
                        if (onSearchChange) {
                            onSearchChange(e.target.value);
                        }
                    }}
                />
            </div>
            <div className="topbar-actions">
                <button 
                    className="topbar-link" 
                    id="topbarSignInBtn" 
                    type="button"
                    onClick={handleSignAction}
                >
                    <i className="fas fa-circle-user"></i>
                    <span id="signInText">Sign In</span>
                </button>
            </div>
            <button 
                className="topbar-icon" 
                type="button" 
                aria-label="Settings"
                onClick={() => onNavigate('account-settings')}
            >
                <i className="fas fa-gear"></i>
            </button>
            <button 
                className="topbar-icon" 
                type="button" 
                aria-label="Notifications"
                onClick={() => onNavigate('notifications')}
            >
                <i className="fas fa-bell"></i>
            </button>
        </header>
    );
};

export default Topbar;
