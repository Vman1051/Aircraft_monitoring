import type { SystemStatus, User } from "../types";

export type PageKey = "dashboard" | "alerts" | "tasks" | "fleet" | "analytics" | "about";

type NavItem = {
  key: PageKey;
  label: string;
  caption: string;
};

const navItems: NavItem[] = [
  { key: "dashboard", label: "Панель", caption: "оперативная сводка" },
  { key: "alerts", label: "Сигналы", caption: "очередь внимания" },
  { key: "tasks", label: "Задачи", caption: "работы и наряды" },
  { key: "fleet", label: "Флот", caption: "борта и агрегаты" },
  { key: "analytics", label: "Аналитика", caption: "RUL и риски" },
  { key: "about", label: "О системе", caption: "данные и методика" },
];

export function AppNavigation({
  activePage,
  currentUser,
  systemStatus,
  onLogout,
  onNavigate,
}: {
  activePage: PageKey;
  currentUser: User;
  systemStatus: SystemStatus | null;
  onLogout: () => void;
  onNavigate: (page: PageKey) => void;
}) {
  return (
    <aside className="app-sidebar">
      <div className="brand-block">
        <span className="brand-mark">IAM</span>
        <div>
          <strong>Aircraft Monitor</strong>
          <small>ВКР prototype</small>
        </div>
      </div>

      <nav className="side-nav" aria-label="Основная навигация">
        {navItems.map((item) => (
          <button
            className={`side-nav-item ${activePage === item.key ? "side-nav-item-active" : ""}`}
            key={item.key}
            onClick={() => onNavigate(item.key)}
            type="button"
          >
            <span>{item.label}</span>
            <small>{item.caption}</small>
          </button>
        ))}
      </nav>

      <div className="sidebar-user">
        <span>{roleLabel(currentUser.role)}</span>
        <strong>{currentUser.full_name ?? currentUser.username}</strong>
        <small>@{currentUser.username}</small>
        <button className="ghost-button sidebar-logout" onClick={onLogout} type="button">
          Выйти
        </button>
      </div>

      <div className="sidebar-status">
        <span className={`status-dot status-${systemStatus?.overall_status ?? "unknown"}`} />
        <div>
          <strong>{systemStatus?.overall_status ?? "loading"}</strong>
          <small>API, БД, GigaChat</small>
        </div>
      </div>
    </aside>
  );
}

function roleLabel(role: User["role"]) {
  if (role === "admin") {
    return "Администратор";
  }
  if (role === "operator") {
    return "Инженер";
  }
  return "Наблюдатель";
}
