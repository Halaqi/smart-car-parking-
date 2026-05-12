import React from "react";
import { Link, useLocation } from "react-router-dom";
import { FaHome, FaCar } from "react-icons/fa";
import "./Sidebar.css";

const Sidebar = () => {
  const location = useLocation();

  return (
    <div className="sidebar">
      <h2 className="sidebar-title">Smart Parking</h2>
      <ul>
        <li className={location.pathname === "/" ? "active" : ""}>
          <Link to="/"><FaHome /> Home</Link>
        </li>
        <li className={location.pathname === "/registeredCars" ? "active" : ""}>
          <Link to="/registeredCars"><FaCar /> Registered Cars</Link>
        </li>
      </ul>
    </div>
  );
};

export default Sidebar;
