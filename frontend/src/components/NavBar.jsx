import { NavLink } from "react-router-dom";

export default function NavBar() {
  return (
    <nav className="navbar">
      <div className="brand">Daily Brew Support Suite</div>
      <div className="nav-links">
        <NavLink to="/chat" className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}>
          Chat
        </NavLink>
        <NavLink to="/eval" className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}>
          Eval
        </NavLink>
        <NavLink to="/orders" className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}>
          Orders
        </NavLink>
        <NavLink to="/tickets" className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}>
          Tickets
        </NavLink>
      </div>
    </nav>
  );
}
