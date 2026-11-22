try {
  if (localStorage.getItem('cap-mentor-theme') === 'dark') {
    document.documentElement.dataset.theme = 'dark';
  }
} catch {
  // The default light theme is available when browser storage is disabled.
}
