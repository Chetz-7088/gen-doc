/**
 * OTP verification controller.
 *
 * This module exports an Express middleware function that validates a one‑time password (OTP)
 * sent to a user during authentication flows. It checks that the required fields are present,
 * verifies the token and expiry, compares the supplied OTP with the stored hashed OTP,
 * clears the OTP on success, and returns a JSON response.
 *
 * @module backend/controllers/authentication/verifyOtp
 */

const User = require('../../models/Users');
const bcrypt = require('bcrypt');

/**
 * Verify a user's OTP.
 *
 * Expects `email`, `otp`, and `token` in the request body.
 * Throws an error with an appropriate HTTP status code if validation fails.
 *
 * @param {Object} req - Express request object.
 * @param {Object} req.body - Request payload.
 * @param {string} req.body.email - User's email address.
 * @param {string|number} req.body.otp - One‑time password supplied by the user.
 * @param {string} req.body.token - OTP token previously generated for the user.
 * @param {Object} res - Express response object.
 * @param {Function} next - Express next middleware function.
 *
 * @returns {Promise<void>} Resolves when the response has been sent or an error is passed to `next`.
 *
 * @throws {Error} Will throw an error with `statusCode` set:
 *   - 400 if required fields are missing, token is invalid, OTP has expired, or OTP is incorrect.
 *   - 401 if the user cannot be found.
 *
 * @example
 * // Example Express route usage:
 * const express = require('express');
 * const router = express.Router();
 * const verifyOtp = require('./verifyOtp');
 *
 * router.post('/verify-otp', verifyOtp);
 */
const verifyOtp = async (req, res, next) => {
    try {
        const { email, otp, token } = req.body;

        // Validate required fields
        if (!email || !otp || !token) {
            const error = new Error("Email, OTP, and token are required.");
            error.statusCode = 400;
            throw error;
        }

        // Find user by email
        const user = await User.findOne({ email });
        if (!user) {
            const error = new Error("User not found.");
            error.statusCode = 401;
            throw error;
        }

        // Verify token matches the stored token
        if (user.otp.token !== token) {
            const error = new Error("Invalid token.");
            error.statusCode = 400;
            throw error;
        }

        // Check OTP expiry
        if (new Date().getTime() > user.otp.expiryTime) {
            const error = new Error("OTP has expired.");
            error.statusCode = 400;
            throw error;
        }

        // Compare supplied OTP with hashed OTP stored in DB
        const otpMatch = await bcrypt.compare(otp.toString(), user.otp.otp);
        if (!otpMatch) {
            const error = new Error("Invalid OTP.");
            error.statusCode = 400;
            throw error;
        }

        // Clear OTP after successful verification
        user.otp.otp = null;
        await user.save();

        // Respond with success
        res.status(200).json({
            message: "OTP verified successfully.",
            status: true
        });

    } catch (error) {
        console.log(error);
        next(error);
    }
};

module.exports = verifyOtp;