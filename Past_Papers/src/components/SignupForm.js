import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import axios from 'axios'; // <-- NEW: Import axios
import './AuthForm.css';
import robotImage from '../assets/robot.png'; // Ensure the path is correct

const SignupForm = () => {
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    firstName: '',
    lastName: '',
    role: 'Student',   // sign-up creates students; admins: python manage.py make_admin <email>
    class: '',
    email: '',
    password: '',
    confirmPassword: ''
  });
  
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [errors, setErrors] = useState({});

  const BACKEND_URL = `${process.env.REACT_APP_API_URL || 'http://127.0.0.1:8000/api'}/signup/`;

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData({
      ...formData,
      [name]: value,
      // Clear class if role changes to Admin
      ...(name === 'role' && value === 'Admin' ? { class: '' } : {})
    });

    if (errors[name]) {
      setErrors({
        ...errors,
        [name]: ''
      });
    }
  };

  const validatePassword = (password) => {
    // Any non-letter, non-digit character counts as special (not just @$!%*?&)
    const regex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z\d\s])\S{6,}$/;
    return regex.test(password);
  };

  const validateForm = () => {
    const newErrors = {};

    if (!formData.firstName.trim()) {
      newErrors.firstName = 'First name is required';
    }

    if (!formData.lastName.trim()) {
      newErrors.lastName = 'Last name is required';
    }

    if (!formData.role) {
      newErrors.role = 'Role must be selected';
    }

    if (formData.role === 'Student' && !formData.class) {
      newErrors.class = 'Class must be selected for students';
    }

    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!formData.email) {
      newErrors.email = 'Email is required';
    } else if (!emailRegex.test(formData.email)) {
      newErrors.email = 'Email must be in proper format';
    }

    if (!formData.password) {
      newErrors.password = 'Password is required';
    } else if (!validatePassword(formData.password)) {
      newErrors.password = 'Password must be at least 6 characters long, include uppercase, lowercase, numbers, and special characters.';
    }

    if (!formData.confirmPassword) {
      newErrors.confirmPassword = 'Please confirm your password';
    } else if (formData.password !== formData.confirmPassword) {
      newErrors.confirmPassword = 'Passwords do not match';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e) => { // <-- Made function async
    e.preventDefault();

    if (validateForm()) {
      const signupData = {
        // IMPORTANT: Map React key 'class' to Django key 'class_name'
        firstName: formData.firstName,
        lastName: formData.lastName,
        email: formData.email,
        role: formData.role,
        class_name: formData.class, 
        password: formData.password,
        confirmPassword: formData.confirmPassword,
      };

      try {
        const response = await axios.post(
          BACKEND_URL,
          signupData
        );
        
        console.log('Sign up successful:', response.data);
        alert('Account created successfully! Please log in.');
        navigate('/login'); // Redirect to login page

      } catch (error) {
        // Handle backend validation errors
        // The error response data often contains a dictionary of field errors or a general 'error' message
        const backendErrors = error.response?.data;
        let errorMsg = "Registration failed. Please check your inputs.";

        if (backendErrors && typeof backendErrors === 'object') {
            // Attempt to extract specific errors (e.g., email already exists)
            errorMsg = Object.values(backendErrors).flat().join(' ');
        }
        
        alert(errorMsg);
        console.error("Signup error:", error.response ? error.response.data : error.message);
      }
    }
  };

  const togglePasswordVisibility = () => {
    setShowPassword(!showPassword);
  };

  const toggleConfirmPasswordVisibility = () => {
    setShowConfirmPassword(!showConfirmPassword);
  };

  return (
    <div className="auth-container">
      <div className="auth-left">
       
        <div className="logo">PP</div>
        <div className="auth-content">
          <h1>Join Our</h1>
          <h1>Learning Community</h1>
          <p>Create your account to start your educational journey</p>
        </div>
        <div className="dots-indicator">
          <span className="dot active"></span>
          <span className="dot"></span>
          <span className="dot"></span>
        </div>
      </div>
      
      <div className="auth-right">
        <div className="form-container">
          <img src={robotImage} alt="Robot" className="robot-image" />
          <div className="back-to-website">
            <a href="/" className="back-link">Back to website →</a>
          </div>
          <div className="form-header">
            <h2>Create an account</h2>
            <p>
              Already have an account? 
              <Link to="/login" className="switch-btn">
                Login here
              </Link>
            </p>
          </div>
          <form onSubmit={handleSubmit} className="auth-form">
            {/* First Name and Last Name Row */}
            <div className="input-row">
              <div className="input-group">
                <input
                  type="text"
                  name="firstName"
                  placeholder="First Name"
                  value={formData.firstName}
                  onChange={handleChange}
                  className={errors.firstName ? 'error' : ''}
                  required
                />
                {errors.firstName && <span className="error-message">{errors.firstName}</span>}
              </div>
              <div className="input-group">
                <input
                  type="text"
                  name="lastName"
                  placeholder="Last Name"
                  value={formData.lastName}
                  onChange={handleChange}
                  className={errors.lastName ? 'error' : ''}
                  required
                />
                {errors.lastName && <span className="error-message">{errors.lastName}</span>}
              </div>
            </div>

            {/* Class Selection (every new account is a student) */}
            {formData.role === 'Student' && (
              <div className="input-group">
                <select
                  name="class"
                  value={formData.class}
                  onChange={handleChange}
                  className={errors.class ? 'error' : ''}
                  required
                >
                  <option value="">Select Class</option>
                  <option value="9th">9th</option>
                  <option value="10th">10th</option>
                </select>
                {errors.class && <span className="error-message">{errors.class}</span>}
              </div>
            )}

            {/* Email Input */}
            <div className="input-group">
              <input
                type="email"
                name="email"
                placeholder="Email"
                value={formData.email}
                onChange={handleChange}
                className={errors.email ? 'error' : ''}
                required
              />
              {errors.email && <span className="error-message">{errors.email}</span>}
            </div>

            {/* Password Input */}
            <div className="input-group">
              <input
                type={showPassword ? "text" : "password"}
                name="password"
                placeholder="Enter your password (min 6 characters)"
                value={formData.password}
                onChange={handleChange}
                className={errors.password ? 'error' : ''}
                minLength="6"
                required
              />
              <span className="password-toggle" onClick={togglePasswordVisibility}>
                {showPassword ? '🙈' : '👁️'}
              </span>
              {errors.password && <span className="error-message">{errors.password}</span>}
            </div>

            {/* Confirm Password Input */}
            <div className="input-group">
              <input
                type={showConfirmPassword ? "text" : "password"}
                name="confirmPassword"
                placeholder="Confirm your password"
                value={formData.confirmPassword}
                onChange={handleChange}
                className={errors.confirmPassword ? 'error' : ''}
                minLength="6"
                required
              />
              <span className="password-toggle" onClick={toggleConfirmPasswordVisibility}>
                {showConfirmPassword ? '🙈' : '👁️'}
              </span>
              {errors.confirmPassword && <span className="error-message">{errors.confirmPassword}</span>}
            </div>

            <button type="submit" className="submit-btn">
              Sign Up
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};

export default SignupForm;