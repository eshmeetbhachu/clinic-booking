import { BrowserRouter, Route, Routes } from 'react-router'
import ApiStatus from './pages/ApiStatus.jsx'
import Login from './pages/Login.jsx'
import Register from './pages/Register.jsx'

export default function App() {
  return (
    <BrowserRouter>
      <header className="border-b border-slate-300 bg-slate-100 px-6 py-4">
        <p className="text-lg font-semibold text-slate-900">Clinic Booking</p>
      </header>
      <Routes>
        <Route path="/" element={<ApiStatus />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
      </Routes>
    </BrowserRouter>
  )
}
