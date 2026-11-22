export default function ErrorMessage({ message }) {
  if (!message) return null
  return <div role="alert" style={{ marginTop: 12, color: '#a94442', background: '#fff1f1', border: '1px solid #f0caca', borderRadius: 7, padding: '10px 12px' }}>{message}</div>
}
