import { beforeEach, describe, expect, it } from 'vitest'
import { applyDarkTheme } from './theme'

describe('fixed dark theme', () => {
  beforeEach(() => {
    window.localStorage.setItem('nexa-theme', 'light')
    document.documentElement.dataset.theme = 'light'
    document.documentElement.classList.remove('dark')
  })

  it('forces dark mode and ignores a saved light preference', () => {
    applyDarkTheme()

    expect(document.documentElement.dataset.theme).toBe('dark')
    expect(document.documentElement.classList.contains('dark')).toBe(true)
    expect(window.localStorage.getItem('nexa-theme')).toBe('light')
  })
})
