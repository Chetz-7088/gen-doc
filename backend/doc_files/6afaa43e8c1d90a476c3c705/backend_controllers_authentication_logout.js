/**
 * Controller for handling user logout.
 *
 * This endpoint simply returns a success response indicating that the user has been logged out.
 * It does not perform any session invalidation logic here; that responsibility may be handled
 * by middleware or other parts of the authentication system.
 *
 * @module backend/controllers/authentication/logout
 */

/**
 * Logout handler.
 *
 * Sends a JSON response confirming successful logout.
 *
 * @async
 * @function logout
 * @param {Object} req - Express request object.
 * @param {Object} res - Express response object.
 * @param {Function} next - Express next middleware function.
 * @returns {Promise<void>}
 *
 * @example
 * // In an Express route
 * const logout = require('./logout');
 * app.post('/logout', logout);
 *
 * @throws Will forward any caught error to the next error handling middleware.
 */
const logout = async (req, res, next) => {
  try {
    // Respond with HTTP 200 and a JSON payload indicating success.
    res
      .status(200)
      .json({ message: 'Logged out successfully', status: true });
  } catch (err) {
    // Forward error to Express error handler.
    next(err);
  }
};

module.exports = logout;