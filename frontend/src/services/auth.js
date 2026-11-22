export function saveSession(token, user) {
  localStorage.setItem('infranex_token', token)
  localStorage.setItem('infranex_user', JSON.stringify(user))
}

export function getUser() {
  try { return JSON.parse(localStorage.getItem('infranex_user')) } catch { return null }
}

export function isAuthenticated() {
  return Boolean(localStorage.getItem('infranex_token'))
}

export function clearSession() {
  localStorage.removeItem('infranex_token')
  localStorage.removeItem('infranex_user')
}
