import React from "react";
import "./VideoCard.css";

const VideoCard = ({ title, src }) => {
  return (
    <div className="video-card">
      <h3>{title}</h3>
      <video src={src} controls autoPlay muted loop />
    </div>
  );
};

export default VideoCard;
