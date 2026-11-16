/**
 * Authentication Login Controller
 *
 * This module exports an Express middleware function that handles user login.
 * It validates the request payload, checks user credentials, and issues a JWT
 * access token upon successful authentication.
 *
 * @module backend/controllers/authentication/login
 */

const User = require('../../models/Users');
const bcrypt = require('bcrypt');
const joi = require('joi');
const jwt = require('jsonwebtoken');
require('dotenv').config();

/**
 * Express middleware to authenticate a user.
 *
 * @async
 * @function login
 * @param {Object} req - Express request object. Expected to contain `email` and `password` in `req.body`.
 * @param {Object} res - Express response object.
 * @param {Function} next - Express next middleware function for error handling.
 *
 * @throws {Error} Throws an error with `statusCode` set to:
 *   - 400 if request validation fails,
 *   - 401 if the user is not found or credentials are invalid.
 *
 * @example
 * // In an Express route:
 * const login = require('./login');
 * app.post('/login', login);
 *
 * // Expected request body:
 * // {
 * //   "email": "user@example.com",
 * //   "password": "securePassword"
 * // }
 *
 * // Successful response (status 201):
 * // {
 * //   "message": "Logged In successfully",
 * //   "status": true,
 * //   "user": { ... },
 * //   "token": "jwt-access-token"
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
            {
                email: formatted_email,
                userID: user._id,
            },
            process.env.ACCESS_KEY_TOKEN,
            { expiresIn: '7d' }
        );

        // Clear any existing OTP data
        user.otp = {};

        // Respond with user data and token
        res.status(201).json({
            message: 'Logged In successfully',
            status: true,
            user: user,
            token: accessToken,
        });
    } catch (error) {
        console.log(error);
        next(error);
    }
};

module.exports = login;

/**
 * Validate login request payload using Joi schema.
 *
 * @function validateLogin
 * @param {Object} data - The request body to validate.
 * @param {string} data.email - User's email address.
 * @param {string} data.password - User's password.
 *
 * @returns {Object} Joi validation result containing `error` (if any) and `value`.
 *
 * @example
 * const { error, value } = validateLogin({ email: 'test@example.com', password: 'secret' });
 * if (error) { /* handle validation errors *\/ }
 */
function validateLogin(data) {
    const schema = joi.object({
        email: joi
            .string()
            .email()
            .required()
            .messages({
                'string.base': 'Email must be a string.',
                'string.email': 'Email format is invalid.',
                'any.required': 'Email is required.',
            }),
        password: joi
            .string()
            .min(6)
            .required()
            .messages({
                'string.base': 'Password must be a string.',
                'string.min': 'Password must be at least 6 characters.',
                'any.required': 'Password is required.',
            }),
    });

    return schema.validate(data, { abortEarly: false });
}