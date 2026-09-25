/**
 * Logout controller.
 *
 * Handles user logout requests by sending a success response.
 *
 * @module backend/controllers/authentication/logout
 */

 /**
  * Asynchronous Express middleware to handle logout.
  *
  * @param {import('express').Request} req - The Express request object.
  * @param {import('express').Response} res - The Express response object.
  * @param {import('express').NextFunction} next - The next middleware function.
  * @returns {Promise<void>} Resolves when the response has been sent.
  *
  * @example
  * // In an Express router:
  * const express = require('express');
  * const router = express.Router();
  * const logout = require('./backend/controllers/authentication/logout');
  *
  * router.post('/logout', logout);
  *
  * // Client receives:
  * // { message: 'Logged out successfully', status: true }
  *
  * @throws Will forward any caught error to the next error‑handling middleware.
  */
const logout = async (req, res, next) => {
  try {
    res
      .status(200)
      .json({ message: 'Logged out successfully', status: true });
  } catch (err) {
    next(err);
  }
};

module.exports = logout;