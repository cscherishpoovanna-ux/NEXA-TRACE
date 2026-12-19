export function applyDarkTheme(): void {
  document.documentElement.dataset.theme = 'dark'
  document.documentElement.classList.add('dark')
}
