/**
 * Authentication controller for handling user login.
 *
 * This module exports a single async function `login` that validates the request payload,
 * authenticates the user against stored credentials, generates a JWT access token,
 * and returns the authenticated user data along with the token.
 *
 * Environment Variables:
 * - `ACCESS_KEY_TOKEN`: Secret key used to sign JWT access tokens.
 *
 * @module backend/controllers/authentication/login
 */

const User = require('../../models/Users');
const bcrypt = require('bcrypt');
const joi = require('joi');
const jwt = require('jsonwebtoken');
require('dotenv').config();

/**
 * Handles user login requests.
 *
 * @async
 * @function login
 * @param {import('express').Request} req - Express request object containing `email` and `password` in `req.body`.
 * @param {import('express').Response} res - Express response object used to send JSON response.
 * @param {import('express').NextFunction} next - Express next middleware function for error handling.
 *
 * @throws {Error} Throws an error with `statusCode` set to:
 *   - 400 if request validation fails,
 *   - 401 if user is not found or credentials are invalid.
 *
 * @example
 * // POST /login
 * // Body: { "email": "user@example.com", "password": "secret123" }
 * // Successful response:
 * // {
 * //   "message": "Logged In successfully",
 * //   "status": true,
 * //   "user": { ... },
 * //   "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6..."
 * // }
 */
const login = async (req, res, next) => {
    console.log('Welcome to login page');

    try {
        const { email, password } = req.body;

        // Validate request payload
        const { error: validationError } = validateLogin(req.body);
        if (validationError) {
            const error = new Error(validationError.details[0].message);
            error.statusCode = 400;
            throw error;
        }

        // Normalize email for case‑insensitive lookup
        const formatted_email = email.toLowerCase();

        // Retrieve user by email
        const user = await User.findOne({ email: formatted_email });
        if (!user) {
            const error = new Error('User not found.');
            error.statusCode = 401; // unauthorized access
            throw error;
        }

        // Verify password hash
        const isMatch = await bcrypt.compare(password, user.password);
        if (!isMatch) {
            const error = new Error('Invalid credentials');
            error.statusCode = 401;
            throw error;
        }

        // Generate JWT access token (valid for 7 days)
        const accessToken = jwt.sign(
            { email: formatted_email, userID: user._id },
            process.env.ACCESS_KEY_TOKEN,
            { expiresIn: '7d' }
        );

        // Clear any OTP data on successful login
        user.otp = {};

        // Respond with user data and token
        res.status(201).json({
            message: 'Logged In successfully',
            status: true,
            user: user,
            token: accessToken
        });
    } catch (error) {
        console.log(error);
        next(error);
    }
};

module.exports = login;

/**
 * Validates login request data using Joi schema.
 *
 * @function validateLogin
 * @param {Object} data - The request payload containing `email` and `password`.
 * @param {string} data.email - User's email address.
 * @param {string} data.password - User's password.
 *
 * @returns {{ error?: import('joi').ValidationError, value: Object }} Validation result.
 *
 * @example
 * const { error, value } = validateLogin({ email: 'test@example.com', password: 'secret' });
 * if (error) {
 *   // handle validation errors
 * }
 */
function validateLogin(data) {
    const schema = joi.object({
        email: joi.string().email().required().messages({
            'string.base': 'Email must be a string.',
            'string.email': 'Email format is invalid.',
            'any.required': 'Email is required.'
        }),
        password: joi.string().min(6).required().messages({
            'string.base': 'Password must be a string.',
            'string.min': 'Password must be at least 6 characters.',
            'any.required': 'Password is required.'
        })
    });

    return schema.validate(data, { abortEarly: false });
}