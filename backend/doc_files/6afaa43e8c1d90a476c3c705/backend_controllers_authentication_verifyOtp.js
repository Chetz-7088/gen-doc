/**
 * Controller for verifying a one-time password (OTP) during the authentication flow.
 *
 * This handler expects `email`, `otp`, and `token` fields in the request body.
 * It validates the presence of these fields, checks the user existence,
 * verifies the token and its expiry, compares the supplied OTP with the
 * stored hashed OTP, clears the OTP on success, and returns a JSON response.
 *
 * @param {Object} req Express request object.
 * @param {Object} req.body - Payload containing verification data.
 * @param {string} req.body.email - The email address of the user attempting verification.
 * @param {string|number} req.body.otp - The OTP entered by the user.
 * @param {string} req.body.token - The OTP token previously generated and stored for the user.
 * @param {Object} res Express response object.
 * @param {Function} next Express next middleware function.
 *
 * @returns {Promise<void>} Sends a JSON response on successful verification or forwards an error.
 *
 * @throws {Error} Throws an error with a `statusCode` property for:
 *   - Missing required fields (400)
 *   - User not found (401)
 *   - Invalid token (400)
 *   - Expired OTP (400)
 *   - Invalid OTP (400)
 *
 * @example
 * // POST /auth/verify-otp
 * // Body: { "email": "user@example.com", "otp": "123456", "token": "abc123" }
 * // Response: { "message": "OTP verified successfully.", "status": true }
 */
const User = require('../../models/Users');
const bcrypt = require('bcrypt');

const verifyOtp = async (req, res, next) => {
    try {
        const { email, otp, token } = req.body;

        // Validate required fields
        if (!email || !otp || !token) {
            const error = new Error("Email, OTP, and token are required.");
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

        // Respond with success message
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