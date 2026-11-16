/**
 * @fileoverview Controller for handling password reset (forgot password) requests.
 * Generates a one‑time password (OTP), stores a hashed version with an expiry,
 * sends the OTP via email, and returns a temporary token for subsequent verification.
 *
 * Expected request body:
 * 
 * { "email": "user@example.com" }
 * 
 *
 * Responses:
 * - **200** – OTP sent successfully, includes a token and resend permission timestamp.
 * - **400** – Validation error for the request payload.
 * - **401** – User not found.
 * - **429** – Too many OTP requests; client must wait before retrying.
 *
 * @requires ../../models/Users
 * @requires bcrypt
 * @requires crypto
 * @requires joi
 * @requires dotenv
 * @requires ../../utils/sendMail
 */

const User = require('../../models/Users');
const bcrypt = require('bcrypt');
const crypto = require('crypto');
const joi = require("joi");
require('dotenv').config();
const sendMail = require('../../utils/sendMail');

// OTP validity period (10 minutes)
const otpExpiryTime = 10 * 60 * 1000;

/**
 * Handles a "forgot password" request.
 *
 * @async
 * @function forgetPass
 * @param {Object} req Express request object.
 * @param {Object} req.body - Request payload.
 * @param {string} req.body.email - Email address of the user requesting a password reset.
 * @param {Object} res Express response object.
 * @param {Function} next Express next middleware function.
 *
 * @throws {Error} 400 – Validation error (invalid or missing email).
 * @throws {Error} 401 – User not found.
 * @throws {Error} 429 – Too many OTP requests; client must wait before retrying.
 *
 * @example
 * // POST /auth/forgot-password
 * // Body: { "email": "user@example.com" }
 * // Returns: { message: "OTP sent successfully", status: true, token: "...", resendPermission: 1623456789000 }
 */
const forgetPass = async (req, res, next) => {
    console.log("Change your password!");

    try {
        const { email } = req.body;

        // Validate request payload
        const { error: validationError } = validateLogin(req.body);
        if (validationError) {
            const error = new Error(validationError.details[0].message);
            error.statusCode = 400;
            throw error;
        }

        // Normalize email for case‑insensitive lookup
        const formatted_email = email.toLowerCase();
        const user = await User.findOne({ email: formatted_email });
        if (!user) {
            const error = new Error("User not found.");
            error.statusCode = 401; // unauthorized access
            throw error;
        }

        // Enforce a minimum interval (1 minute) between OTP requests
        const sendTime = new Date(user.otp.sendTime);
        sendTime.setMinutes(sendTime.getMinutes() + 1);
        const updatedTime = sendTime.getTime();

        if (user.otp.otp && updatedTime > Date.now()) {
            const remainingSec = Math.floor((updatedTime - Date.now()) / 1000);
            const error = new Error(
                `Multiple OTP requests. Please wait for ${remainingSec} sec or try entering the OTP already sent on your email.`
            );
            error.statusCode = 429;
            throw error;
        }

        // Generate a 6‑digit numeric OTP and hash it for storage
        const otp = crypto.randomInt(100000, 1000000);
        const hashedOtp = await bcrypt.hash(otp.toString(), 10);

        // Generate a random token to be returned to the client
        const token = crypto.randomBytes(32).toString('hex');

        // Store OTP details on the user document
        user.otp = {
            otp: hashedOtp,
            sendTime: Date.now(),
            token: token,
            expiryTime: Date.now() + otpExpiryTime,
        };

        await user.save();

        // Send the plain OTP via email
        sendMail(otp, formatted_email);

        // Respond with success and token information
        res.status(200).json({
            message: "OTP sent successfully",
            status: true,
            token: token,
            resendPermission: user.otp.sendTime + (60 * 1000), // client can retry after 1 minute
        });

    } catch (error) {
        console.log(error);
        next(error);
    }
};

module.exports = forgetPass;

/**
 * Validates the request payload for the forgot‑password endpoint.
 *
 * @function validateLogin
 * @param {Object} data - The data to validate (expected to contain an `email` field).
 * @returns {Object} Joi validation result containing `error` (if any) and `value`.
 *
 * @example
 * const { error, value } = validateLogin({ email: "user@example.com" });
 * if (error) { /* handle validation error *\/ }
 */
function validateLogin(data) {
    const schema = joi.object({
        email: joi.string().email().required().messages({
            "string.base": "Email must be a string.",
            "string.email": "Email format is invalid.",
            "any.required": "Email is required.",
        })
    });

    return schema.validate(data, {
        abortEarly: false
    });
}