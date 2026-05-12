import React from "react";
import "./SlotGrid.css";

const SlotGrid = ({ slots }) => {
  return (
    <div className="slot-grid">
      {slots.map((slot, i) => (
        <div
          key={i}
          className={`slot ${slot.occupied ? "occupied" : "free"}`}
        >
          Slot {i + 1}
        </div>
      ))}
    </div>
  );
};

export default SlotGrid;
