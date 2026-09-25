/**
 * @fileoverview
 * Controller for handling password reset (forgot password) requests.
 * Generates a one‑time password (OTP), stores a hashed version with an expiry,
 * sends the OTP via email, and returns a temporary token for subsequent verification.
 *
 * The flow:
 * 1. Validate the incoming email address.
 * 2. Locate the user; if not found, respond with an unauthorized error.
 * 3. Enforce a minimum interval between OTP requests (1 minute).
 * 4. Generate a numeric OTP, hash it, and store it together with a token and timestamps.
 * 5. Email the plain OTP to the user.
 * 6. Respond with success, the temporary token, and the next allowed resend time.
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
 * @param {import('express').Request} req - Express request object containing `email` in the body.
 * @param {import('express').Response} res - Express response object used to send JSON output.
 * @param {import('express').NextFunction} next - Express next middleware function for error handling.
 *
 * @throws {Error} 400 - Validation error when the supplied email is missing or malformed.
 * @throws {Error} 401 - When no user exists for the provided email address.
 * @throws {Error} 429 - When an OTP was recently sent and the client must wait before requesting another.
 *
 * @example
 * // POST /api/auth/forgot-password
 * // Body: { "email": "user@example.com" }
 * // Successful response:
 * // {
 * //   "message": "OTP sent successfully",
 * //   "status": true,
 * //   "token": "a1b2c3...",
 * //   "resendPermission": 1623847200000
 * // }
 *
 * @returns {Promise<void>} Sends a JSON response; does not return a value.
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

        // Enforce a 1‑minute cooldown between OTP requests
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

        // Generate a 6‑digit OTP and hash it for storage
        const otp = crypto.randomInt(100000, 1000000);
        const hashedOtp = await bcrypt.hash(otp.toString(), 10);

        // Generate a random token to be used for OTP verification later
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
            resendPermission: user.otp.sendTime + (60 * 1000), // timestamp when next OTP can be requested
        });

    } catch (error) {
        console.log(error);
        next(error);
    }
};

module.exports = forgetPass;

/**
 * Validates the request body for the forgot‑password endpoint.
 *
 * @function validateLogin
 * @param {Object} data - The request payload to validate.
 * @param {string} data.email - Email address of the user requesting a password reset.
 *
 * @returns {{ error?: import('joi').ValidationError, value: Object }}
 *   The result of Joi validation; `error` is present when validation fails.
 *
 * @example
 * const { error } = validateLogin({ email: "invalid" });
 * // error.message => '"email" must be a valid email'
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