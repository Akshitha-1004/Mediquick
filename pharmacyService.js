import React from 'react'

const Footer = () => {
  return (
    <footer className="bg-gray-800 text-white">
      <div className="max-w-7xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          {/* Company Info */}
          <div className="col-span-1 md:col-span-2">
            <div className="flex items-center space-x-2 mb-4">
              <div className="w-6 h-6 bg-blue-500 rounded flex items-center justify-center">
                <span className="text-white font-bold text-xs">MQ</span>
              </div>
              <span className="text-lg font-bold">MediQuick</span>
            </div>
            <p className="text-gray-300 text-sm mb-4">
              Your trusted partner for emergency medicine delivery. 
              Fast, reliable, and always there when you need us.
            </p>
            <div className="flex space-x-4">
              <button className="text-gray-300 hover:text-white transition-colors">
                <span className="sr-only">Facebook</span>
                {/* Icon would go here */}
                FB
              </button>
              <button className="text-gray-300 hover:text-white transition-colors">
                <span className="sr-only">Twitter</span>
                TW
              </button>
              <button className="text-gray-300 hover:text-white transition-colors">
                <span className="sr-only">Instagram</span>
                IG
              </button>
            </div>
          </div>

          {/* Quick Links */}
          <div>
            <h3 className="text-sm font-semibold uppercase tracking-wider mb-4">
              Quick Links
            </h3>
            <ul className="space-y-2">
              <li>
                <a href="/about" className="text-gray-300 hover:text-white text-sm transition-colors">
                  About Us
                </a>
              </li>
              <li>
                <a href="/contact" className="text-gray-300 hover:text-white text-sm transition-colors">
                  Contact
                </a>
              </li>
              <li>
                <a href="/privacy" className="text-gray-300 hover:text-white text-sm transition-colors">
                  Privacy Policy
                </a>
              </li>
              <li>
                <a href="/terms" className="text-gray-300 hover:text-white text-sm transition-colors">
                  Terms of Service
                </a>
              </li>
            </ul>
          </div>

          {/* Emergency */}
          <div>
            <h3 className="text-sm font-semibold uppercase tracking-wider mb-4 text-red-400">
              Emergency
            </h3>
            <div className="space-y-2">
              <p className="text-gray-300 text-sm">
                For medical emergencies, call:
              </p>
              <a 
                href="tel:108" 
                className="text-red-400 hover:text-red-300 font-semibold text-lg transition-colors"
              >
                108
              </a>
              <p className="text-gray-300 text-xs mt-2">
                24/7 Emergency Services
              </p>
            </div>
          </div>
        </div>

        <div className="mt-8 pt-8 border-t border-gray-700">
          <p className="text-gray-300 text-sm text-center">
            © 2024 MediQuick. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  )
}

export default Footer