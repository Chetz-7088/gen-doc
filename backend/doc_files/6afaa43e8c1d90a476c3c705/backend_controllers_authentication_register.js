/**
 * @fileoverview Controller for handling user registration.
 *
 * This module defines the `register` middleware function that validates incoming
 * registration data, checks for duplicate email/username, hashes the password,
 * creates a new user document, and returns a success response.
 *
 * Dependencies:
 * - {@link ../../models/Users} – Mongoose model for the `User` collection.
 * - {@link bcrypt} – Library for hashing passwords.
 * - {@link joi} – Schema validation library.
 *
 * @module backend/controllers/authentication/register
 */

const User = require('../../models/Users');
const bcrypt = require('bcrypt');
const joi = require('joi'); // For detailed validations

/**
 * Register a new user.
 *
 * This Express middleware validates the request body, ensures the email and
 * username are unique, hashes the password, saves the user to the database,
 * and sends a JSON response with the created user's ID.
 *
 * @param {Object} req - Express request object.
 * @param {Object} req.body - The registration payload.
 * @param {string} req.body.firstName - User's first name.
 * @param {string} req.body.lastName - User's last name.
 * @param {string} req.body.username - Desired username (must be unique).
 * @param {string} req.body.email - User's email address (must be unique).
 * @param {string} req.body.batteryType - Type of battery the user uses.
 * @param {string} req.body.address - Street address.
 * @param {string} req.body.city - City name.
 * @param {string} req.body.state - State or province.
 * @param {string} req.body.country - Country name.
 * @param {string} req.body.phone - Contact phone number.
 * @param {string} req.body.password - Plain‑text password.
 *
 * @param {Object} res - Express response object.
 * @param {Function} next - Express next middleware function.
 *
 * @returns {Promise<void>} Sends a JSON response or forwards an error.
 *
 * @throws {Error} Validation errors (statusCode 400).
 * @throws {Error} Duplicate email or username (statusCode 400).
 *
 * @example
 * // Using Express
 * const express = require('express');
 * const router = express.Router();
 * const register = require('./backend/controllers/authentication/register');
 *
 * router.post('/register', register);
 */
const register = async (req, res, next) => {
    console.log('Welcome to user data submission');

    try {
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

        // Validate request payload
        const { error: validationError } = validateUser(req.body);
        if (validationError) {
            const error = new Error(validationError.details[0].message);
            error.statusCode = 400;
            throw error;
        }

        // Hash password before storing
        const en_password = await bcrypt.hash(password, 10);

        // Normalise email for case‑insensitive comparison
        const formatted_email = email.toLowerCase();

        // Ensure email uniqueness
        if (await User.findOne({ email: formatted_email })) {
            const error = new Error('This email id already exists.');
            error.statusCode = 400;
            throw error;
        }

        // Ensure username uniqueness
        if (await User.findOne({ username })) {
            const error = new Error('This username already exists.');
            error.statusCode = 400;
            throw error;
        }

        // Normalise names for consistency
        const formatted_firstName = firstName.toLowerCase();
        const formatted_lastName = lastName.toLowerCase();

        // Create new user document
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

        // Persist user to the database
        await newUser.save();

        // Respond with success payload
        res.status(201).json({
            message: 'User registered successfully',
            userId: newUser._id,
            status: true,
        });
    } catch (error) {
        console.log(error);
        next(error);
    }
};

module.exports = register;

/**
 * Validate registration payload using Joi schema.
 *
 * @param {Object} data - The raw request body.
 * @returns {{ error?: import('joi').ValidationError }} Validation result.
 *
 * @throws {Error} If the schema definition itself is invalid (unlikely).
 *
 * @example
 * const { error } = validateUser(req.body);
 * if (error) { /* handle validation error *\/ }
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
            .min(5)
            .max(100)
            .required()
            .messages({
                'string.base': 'Address must be a string.',
                'string.min': 'Address must be at least 5 characters.',
                'string.max': 'Address cannot exceed 100 characters.',
                'any.required': 'Address is required.',
            }),
        city: joi
            .string()
            .min(2)
            .max(50)
            .required()
            .messages({
                'string.base': 'City must be a string.',
                'string.min': 'City must be at least 2 characters.',
                'string.max': 'City cannot exceed 50 characters.',
                'any.required': 'City is required.',
            }),
        state: joi
            .string()
            .min(2)
            .max(50)
            .required()
            .messages({
                'string.base': 'State must be a string.',
                'string.min': 'State must be at least 2 characters.',
                'string.max': 'State cannot exceed 50 characters.',
                'any.required': 'State is required.',
            }),
        country: joi
            .string()
            .min(2)
            .max(50)
            .required()
            .messages({
                'string.base': 'Country must be a string.',
                'string.min': 'Country must be at least 2 characters.',
                'string.max': 'Country cannot exceed 50 characters.',
                'any.required': 'Country is required.',
            }),
        phone: joi
            .string()
            .pattern(/^[0-9]{7,15}$/)
            .required()
            .messages({
                'string.base': 'Phone must be a string of digits.',
                'string.pattern.base':
                    'Phone must contain only numbers and be 7 to 15 digits long.',
                'any.required': 'Phone is required.',
            }),
        password: joi
            .string()
            .min(8)
            .required()
            .messages({
                'string.base': 'Password must be a string.',
                'string.min': 'Password must be at least 8 characters.',
                'any.required': 'Password is required.',
            }),
    });

    // Validate the provided data against the schema
    return schema.validate(data, { abortEarly: false });
}