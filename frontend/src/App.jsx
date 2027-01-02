import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import Header from './components/Header.jsx'
import RequireRole from './components/RequireRole.jsx'
import BookAppointment from './pages/BookAppointment.jsx'
import DailySchedule from './pages/DailySchedule.jsx'
import Doctors from './pages/Doctors.jsx'
import Login from './pages/Login.jsx'
import MyAppointments from './pages/MyAppointments.jsx'
import Register from './pages/Register.jsx'
import { homePage } from './session.js'

/** For / and unknown addresses. */
function GoHome() {
  return <Navigate to={homePage()} replace />
}

export default function App() {
  return (
    <BrowserRouter>
      <Header />
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route
          path="/doctors"
          element={
            <RequireRole role="patient">
              <Doctors />
            </RequireRole>
          }
        />
        <Route
          path="/doctors/:doctorId/book"
          element={
            <RequireRole role="patient">
              <BookAppointment />
            </RequireRole>
          }
        />
        <Route
          path="/appointments"
          element={
            <RequireRole role="patient">
              <MyAppointments />
            </RequireRole>
          }
        />
        <Route
          path="/schedule"
          element={
            <RequireRole role="staff">
              <DailySchedule />
            </RequireRole>
          }
        />
        <Route path="*" element={<GoHome />} />
      </Routes>
    </BrowserRouter>
  )
}
