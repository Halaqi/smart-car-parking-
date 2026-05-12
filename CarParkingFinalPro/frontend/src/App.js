import React from "react";
import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import Sidebar from "./components/Sidebar";
import Home from "./pages/Home";
import RegisteredCars from "./pages/RegisteredCars";
import "./App.css";

function App() {
  return (
    <Router>
      <div className="app">
        <Sidebar />
        <div className="content">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/registeredCars" element={<RegisteredCars />} />
          </Routes>
        </div>
      </div>
    </Router>
  );
}

export default App;
