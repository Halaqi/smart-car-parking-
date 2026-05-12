import React, { useState } from "react";
import axios from "axios";
import "./RegisteredCars.css";

function RegisteredCar() {
  const [formData, setFormData] = useState({
    id_no: "",
    fullName: "",
    plateNumber: ""
  });
  const [cars, setCars] = useState([]);
  const [searchId, setSearchId] = useState("");
  const [searchResult, setSearchResult] = useState(null);

  const API = "http://127.0.0.1:8000/cars";

  const clear_inputs = async () => {
    formData.id_no = '';
    formData.fullName = '';
    formData.plateNumber = '';

  };
  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const saveCar = async () => {
    try {
      await axios.post(API, {
        id_no: formData.id_no,
        full_name: formData.fullName,
        plate_number: formData.plateNumber
      });
      alert("Car saved successfully!");
      showCars();
      clear_inputs();

    } catch (err) {
      alert("Error: " + err.response?.data?.detail);
    }
  };

  const showCars = async () => {
    const res = await axios.get(API);
    setCars(res.data);
  };

  const searchCar = async () => {
    try {
      const res = await axios.get(`${API}/${searchId}`);
      setSearchResult(res.data);
    } catch {
      alert("Car not found!");
    }
  };

  const updateCar = async () => {
    try {
      await axios.put(`${API}/${formData.id_no}`, {
        id_no: formData.id_no,
        full_name: formData.fullName,
        plate_number: formData.plateNumber
      });
      alert("Car updated!");
      showCars();
      clear_inputs();
    } catch {
      alert("Update failed");
    }
  };

  const deleteCar = async () => {
    try {
      await axios.delete(`${API}/${formData.id_no}`);
      alert("Car deleted!");
      showCars();
    } catch {
      alert("Delete failed");
    }
  };

  return (
    <div className="cars-container">
      <h2 className="page-title"> Car Registration</h2>

      {/* Form Section */}
      <div className="card-section">
        <div className="card">
          <h3 className="card-title">Register / Update Car</h3>
          <input
            className="form-input"
            type="text"
            name="id_no"
            placeholder="ID No"
            value={formData.id_no}
            onChange={handleChange}
          />
          <input
            className="form-input"
            type="text"
            name="fullName"
            placeholder="Full Name"
            value={formData.fullName}
            onChange={handleChange}
          />
          <input
            className="form-input"
            type="text"
            name="plateNumber"
            placeholder="Plate Number"
            value={formData.plateNumber}
            onChange={handleChange}
          />

          <div className="btn-group">
            <button className="action-btn save" onClick={saveCar}>
              Save
            </button>
            <button className="action-btn update" onClick={updateCar}>
              Update
            </button>
            <button className="action-btn delete" onClick={deleteCar}>
              Delete
            </button>
            <button className="action-btn show" onClick={showCars}>
              Show All
            </button>
          </div>
        </div>

        <div className="card">
          <h3 className="card-title">Search Car</h3>
          <input
            className="form-input"
            type="text"
            placeholder="Search by ID No"
            value={searchId}
            onChange={(e) => setSearchId(e.target.value)}
          />
          <button className="action-btn search" onClick={searchCar}>
            Search
          </button>

          {searchResult && (
            <table className="result-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>ID No</th>
                  <th>Full Name</th>
                  <th>Plate</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>{searchResult.id}</td>
                  <td>{searchResult.id_no}</td>
                  <td>{searchResult.full_name}</td>
                  <td>{searchResult.plate_number}</td>
                </tr>
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* List Section */}
      <div className="list-section">
        <h3>All Registered Cars</h3>
        <table className="cars-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>ID No</th>
              <th>Full Name</th>
              <th>Plate Number</th>
              <th>Created At</th>
            </tr>
          </thead>
          <tbody>
            {cars.map((car) => (
              <tr key={car.id}>
                <td>{car.id}</td>
                <td>{car.id_no}</td>
                <td>{car.full_name}</td>
                <td>{car.plate_number}</td>
                <td>{car.created_at}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default RegisteredCar;
