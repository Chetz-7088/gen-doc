/**
 * @fileoverview Controller for handling user registration.
 *
 * This module exports an asynchronous Express middleware function that validates
 * incoming registration data, checks for duplicate email/username, hashes the
 * password, creates a new user document, and returns a success response.
 *
 * Dependencies:
 * - {@link ../../models/Users} – Mongoose model for user documents.
 * - {@link bcrypt} – Library for hashing passwords.
 * - {@link joi} – Schema validation library.
 *
 * @module backend/controllers/authentication/register
 */

const User = require('../../models/Users');
const bcrypt = require('bcrypt');
const joi = require('joi'); // For detailed validations

/**
 * Express middleware to register a new user.
 *
 * @async
 * @function register
 * @param {import('express').Request} req - Express request object containing user data in `req.body`.
 * @param {import('express').Response} res - Express response object used to send JSON response.
 * @param {import('express').NextFunction} next - Callback to forward errors to the error‑handling middleware.
 *
 * @returns {Promise<void>} Resolves when the response has been sent or an error is passed to `next`.
 *
 * @throws {Error} Throws with `statusCode` 400 for validation errors or duplicate entries.
 *
 * @example
 * // In an Express router:
 * const express = require('express');
 * const router = express.Router();
 * const register = require('./register');
 *
 * router.post('/register', register);
 */
const register = async (req, res, next) => {
    console.log('Welcome to user data submission');

    try {
        // Extract required fields from request body
        const {
            firstName,
            lastName,
            username,
            email,
            batteryType,
            address,
            city,
            state,
            country,
            phone,
            password,
        } = req.body;

        // Hash the plain‑text password with a salt round of 10
        const en_password = await bcrypt.hash(password, 10);

        // Validate the incoming data against the Joi schema
        const { error: validationError } = validateUser(req.body);
        if (validationError) {
            const error = new Error(validationError.details[0].message);
            error.statusCode = 400;
            throw error;
        }

        // Normalize email for case‑insensitive uniqueness check
        const formatted_email = email.toLowerCase();

        // Ensure email is not already registered
        if (await User.findOne({ email: formatted_email })) {
            const error = new Error('This email id already exists.');
            error.statusCode = 400;
            throw error;
        }

        // Ensure username is not already taken
        if (await User.findOne({ username })) {
            const error = new Error('This username already exists.');
            error.statusCode = 400;
            throw error;
        }

        // Normalize names to lower case for consistent storage
        const formatted_firstName = firstName.toLowerCase();
        const formatted_lastName = lastName.toLowerCase();

        // Create a new user document
        const newUser = new User({
            firstName: formatted_firstName,
            lastName: formatted_lastName,
            username,
            email: formatted_email,
            batteryType,
            address,
            city,
            state,
            country,
            phone,
            password: en_password,
        });

        // Persist the user to the database
        await newUser.save();

        // Respond with success payload
        res.status(201).json({
            message: 'User registered successfully',
            userId: newUser._id,
            status: true,
        });
    } catch (error) {
        console.log(error);
        // Forward error to centralized error handler
        next(error);
    }
};

module.exports = register;

/**
 * Validates user registration data using Joi.
 *
 * @function validateUser
 * @param {Object} data - The raw registration payload (typically `req.body`).
 * @param {string} data.firstName - User's first name.
 * @param {string} data.lastName - User's last name.
 * @param {string} data.username - Desired username.
 * @param {string} data.email - User's email address.
 * @param {string} data.batteryType - Type of battery (application‑specific).
 * @param {string} data.address - Street address.
 * @param {string} data.city - City name.
 * @param {string} data.state - State or province.
 * @param {string} data.country - Country name.
 * @param {string} data.phone - Contact phone number.
 * @param {string} data.password - Plain‑text password.
 *
 * @returns {{ error?: import('joi').ValidationError }} Validation result; `error` is present when validation fails.
 *
 * @example
 * const { error } = validateUser(req.body);
 * if (error) {
 *   // handle validation error
 * }
 */
function validateUser(data) {
    const schema = joi.object({
        firstName: joi
            .string()
            .min(2)
            .max(50)
            .required()
            .messages({
                'string.base': 'First name must be a string.',
                'string.min': 'First name must be at least 2 characters.',
                'string.max': 'First name cannot exceed 50 characters.',
                'any.required': 'First name is required.',
            }),
        lastName: joi
            .string()
            .min(2)
            .max(50)
            .required()
            .messages({
                'string.base': 'Last name must be a string.',
                'string.min': 'Last name must be at least 2 characters.',
                'string.max': 'Last name cannot exceed 50 characters.',
                'any.required': 'Last name is required.',
            }),
        username: joi
            .string()
            .min(3)
            .max(20)
            .required()
            .messages({
                'string.base': 'Username must be a string.',
                'string.min': 'Username must be at least 3 characters.',
                'string.max': 'Username cannot exceed 20 characters.',
                'any.required': 'Username is required.',
            }),
        email: joi
            .string()
            .email()
            .required()
            .messages({
                'string.base': 'Email must be a string.',
                'string.email': 'Email format is invalid.',
                'any.required': 'Email is required.',
            }),
        batteryType: joi
            .string()
            .required()
            .messages({
                'string.base': 'Battery type must be a string.',
                'any.required': 'Battery type is required.',
            }),
        address: joi
            .string()
            .required()
            .messages({
                'string.base': 'Address must be a string.',
                'any.required': 'Address is required.',
            }),
        city: joi
            .string()
            .required()
            .messages({
                'string.base': 'City must be a string.',
                'any.required': 'City is required.',
            }),
        state: joi
            .string()
            .required()
            .messages({
                'string.base': 'State must be a string.',
                'any.required': 'State is required.',
            }),
        country: joi
            .string()
            .required()
            .messages({
                'string.base': 'Country must be a string.',
                'any.required': 'Country is required.',
            }),
        phone: joi
            .string()
            .pattern(/^[0-9]{7,15}$/)
            .required()
            .messages({
                'string.base': 'Phone must be a string of digits.',
                'string.pattern.base': 'Phone must contain 7 to 15 digits.',
                'any.required': 'Phone is required.',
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

    // Perform validation and return the result
    return schema.validate(data, { abortEarly: false });
}