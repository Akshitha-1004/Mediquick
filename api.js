import React from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import Navbar from './components/Navbar'
import Footer from './components/Footer'

// Auth Pages
import Login from './pages/Auth/Login'
import Register from './pages/Auth/Register'
import ForgotPassword from './pages/Auth/ForgotPassword'

// User Pages
import UserDashboard from './pages/User/Dashboard'
import BookMedicine from './pages/User/BookMedicine'
import MyOrders from './pages/User/MyOrders'

// Pharmacy Pages
import PharmacyDashboard from './pages/Pharmacy/Dashboard'
import StockManagement from './pages/Pharmacy/StockManagement'
import PharmacyOrders from './pages/Pharmacy/PharmacyOrders'

function App() {
  return (
    <AuthProvider>
      <Router>
        <div className="min-h-screen bg-gray-50 flex flex-col">
          <Navbar />
          <main className="flex-grow">
            <Routes>
              {/* Auth Routes */}
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              <Route path="/forgot-password" element={<ForgotPassword />} />

              {/* User Routes */}
              <Route path="/user/dashboard" element={<UserDashboard />} />
              <Route path="/user/medicines" element={<BookMedicine />} />
              <Route path="/user/orders" element={<MyOrders />} />

              {/* Pharmacy Routes */}
              <Route path="/pharmacy/dashboard" element={<PharmacyDashboard />} />
              <Route path="/pharmacy/stock" element={<StockManagement />} />
              <Route path="/pharmacy/orders" element={<PharmacyOrders />} />

              {/* Default Route */}
              <Route path="/" element={<Navigate to="/login" replace />} />
            </Routes>
          </main>
          <Footer />
        </div>
      </Router>
    </AuthProvider>
  )
}

export default App