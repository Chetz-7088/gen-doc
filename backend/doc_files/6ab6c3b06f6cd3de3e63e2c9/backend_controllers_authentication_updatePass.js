/**
 * @fileoverview Controller for handling password updates during authentication.
 * This module validates the incoming request, verifies the OTP token,
 * hashes the new password, updates the user record, and returns an appropriate response.
 *
 * Expected request body:
 *   - email: User's email address (string, required)
 *   - token: OTP token previously sent to the user (string, required)
 *   - password: New password (string, minimum 6 characters, required)
 *
 * Errors are thrown with appropriate HTTP status codes and propagated to the
 * Express error handling middleware via `next(error)`.
 */

const User = require('../../models/Users');
const bcrypt = require('bcrypt');
const joi = require("joi");

/**
 * Updates a user's password after validating the request payload and OTP token.
 *
 * @async
 * @function updatePass
 * @param {Object} req - Express request object.
 * @param {Object} req.body - Request payload containing `email`, `token`, and `password`.
 * @param {string} req.body.email - User's email address.
 * @param {string} req.body.token - OTP token for verification.
 * @param {string} req.body.password - New password to be set.
 * @param {Object} res - Express response object.
 * @param {Function} next - Express next middleware function for error handling.
 *
 * @throws {Error} Throws with statusCode 400 if validation fails or required fields are missing.
 * @throws {Error} Throws with statusCode 401 if the user cannot be found.
 * @throws {Error} Throws with statusCode 400 if the provided OTP token does not match.
 *
 * @example
 * // Example Express route usage
 * const express = require('express');
 * const router = express.Router();
 * const updatePass = require('./backend/controllers/authentication/updatePass');
 *
 * router.post('/reset-password', updatePass);
 *
 * @returns {Promise<void>}
 */
const updatePass = async (req, res, next) => {
    try {
        const { email, token, password } = req.body;

        // Validate request payload before any processing
        const { error: validationError } = validateData(req.body);
        if (validationError) {
            const error = new Error(validationError.details[0].message);
            error.statusCode = 400;
            throw error;
        }

        // Ensure essential fields are present (redundant after Joi validation but kept for safety)
        if (!email || !token) {
            const error = new Error("Email and token are required.");
            error.statusCode = 400;
            throw error;
        }

        // Retrieve user by email
        const user = await User.findOne({ email });
        if (!user) {
            const error = new Error("User not found.");
            error.statusCode = 401;
            throw error;
        }

        // Verify OTP token matches the stored token
        if (user.otp.token !== token) {
            const error = new Error("Invalid token.");
            error.statusCode = 400;
            throw error;
        }

        // Hash the new password securely
        const en_password = await bcrypt.hash(password, 10);

        // Update user credentials and clear OTP data
        user.password = en_password;
        user.otp = {};
        await user.save();

        // Respond with success
        res.status(200).json({
            message: "Password Updated Successfully.",
            status: true
        });

    } catch (error) {
        // Log the error for debugging purposes and forward to error middleware
        console.log(error);
        next(error);
    }
};

module.exports = updatePass;

/**
 * Validates the request data using Joi schema.
 *
 * @function validateData
 * @param {Object} data - The data object to validate (should contain `email`, `token`, `password`).
 * @returns {{ error?: import('joi').ValidationError, value: any }} Validation result containing any error and the validated value.
 *
 * @example
 * const { error, value } = validateData(req.body);
 * if (error) { /* handle validation error *\/ }
 */
function validateData(data) {
    const schema = joi.object({
        email: joi.string().email().required().messages({
            "string.base": "Email must be a string.",
            "string.email": "Email format is invalid.",
            "any.required": "Email is required.",
        }),
        token: joi.string().required().messages({
            "any.required": "Token is required.",
        }),
        password: joi.string().min(6).required().messages({
            "string.base": "Password must be a string.",
            "string.min": "Password must be at least 6 characters.",
            "any.required": "Password is required.",
        }),
    });

    // Perform validation without aborting early to collect all errors
    return schema.validate(data, {
        abortEarly: false
    });
}