/**
 * Controller for handling password updates after a password reset request.
 *
 * This module exports a single asynchronous Express middleware function `updatePass`
 * which validates the incoming request, verifies the reset token, hashes the new
 * password, updates the user record, and returns a success response.
 *
 * @module backend/controllers/authentication/updatePass
 */

const User = require('../../models/Users');
const bcrypt = require('bcrypt');
const joi = require("joi");

/**
 * Express middleware to update a user's password.
 *
 * The request body must contain `email`, `token`, and `password`. The function
 * validates the payload, checks that the provided token matches the one stored
 * for the user, hashes the new password, clears the OTP data, and persists the
 * changes.
 *
 * @async
 * @param {Object} req - Express request object.
 * @param {Object} req.body - The request payload.
 * @param {string} req.body.email - User's email address.
 * @param {string} req.body.token - Password reset token previously generated.
 * @param {string} req.body.password - New password (minimum 6 characters).
 * @param {Object} res - Express response object.
 * @param {Function} next - Express next middleware function.
 *
 * @returns {Promise<void>} Sends a JSON response on success; otherwise forwards
 *                          an error to the next error‑handling middleware.
 *
 * @throws {Error} Throws with statusCode 400 for validation errors or missing
 *                 fields, 401 if the user does not exist, and 400 if the token
 *                 is invalid.
 *
 * @example
 * // Example request payload:
 * // POST /api/auth/update-password
 * // {
 * //   "email": "user@example.com",
 * //   "token": "123456",
 * //   "password": "newSecret123"
 * // }
 *
 * // In an Express route:
 * // const updatePass = require('./updatePass');
 * // router.post('/update-password', updatePass);
 */
const updatePass = async (req, res, next) => {
    try {
        const { email, token, password } = req.body;
        // Hash the new password before storing it.
        const en_password = await bcrypt.hash(password, 10);

        // Validate request payload using Joi schema.
        const { error: validationError } = validateData(req.body);
        if (validationError) {
            const error = new Error(validationError.details[0].message);
            error.statusCode = 400;
            throw error;
        }

        // Ensure required fields are present.
        if (!email || !token) {
            const error = new Error("Email and token are required.");
            error.statusCode = 400;
            throw error;
        }

        // Retrieve the user by email.
        const user = await User.findOne({ email });
        if (!user) {
            const error = new Error("User not found.");
            error.statusCode = 401;
            throw error;
        }

        // Verify that the provided token matches the stored OTP token.
        if (user.otp.token !== token) {
            const error = new Error("Invalid token.");
            error.statusCode = 400;
            throw error;
        }

        // Update password and clear OTP data.
        user.password = en_password;
        user.otp = {};
        await user.save();

        // Respond with success.
        res.status(200).json({
            message: "Password Updated Successfully.",
            status: true
        });

    } catch (error) {
        console.log(error);
        next(error);
    }
};

module.exports = updatePass;

/**
 * Validates the request data for password update using Joi.
 *
 * @param {Object} data - The data object to validate.
 * @param {string} data.email - User's email address.
 * @param {string} data.token - Password reset token.
 * @param {string} data.password - New password.
 *
 * @returns {{ error?: import('joi').ValidationError, value: any }}
 *          The result of Joi validation. `error` is present when validation fails.
 *
 * @example
 * const { error, value } = validateData({
 *   email: "user@example.com",
 *   token: "123456",
 *   password: "newSecret123"
 * });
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

    // Abort early is disabled to collect all validation errors.
    return schema.validate(data, {
        abortEarly: false
    });
}