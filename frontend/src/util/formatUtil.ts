export const formatDuration = (seconds: number) => {
  const totalMinutes = Math.round(seconds / 60);
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;

  if (hours >= 24 && hours % 24 === 0 && minutes === 0) {
    const days = hours / 24;
    return `${days} day${days > 1 ? "s" : ""}`;
  }
  if (!hours) return `${minutes} min`;
  return minutes ? `${hours} h ${minutes} min` : `${hours} h`;
};

export const formatTimeAgo = (date: string) => {
  const s = (Date.now() - new Date(date).getTime()) / 1000;
  if (s < 90) return "just now";
  if (s < 5400) return Math.round(s / 60) + " min ago";
  if (s < 129600) return Math.round(s / 3600) + "h ago";
  return Math.round(s / 86400) + " days ago";
};
