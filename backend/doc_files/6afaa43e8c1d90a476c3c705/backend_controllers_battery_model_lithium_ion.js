/**
 * @fileoverview
 * Express router handling Lithium‑Ion battery data submissions.
 * Validates incoming request payload, retrieves the associated user,
 * invokes the machine‑learning model to predict Remaining Useful Life (RUL),
 * stores the result in the user's battery data history (capped at 100 entries),
 * and returns the prediction to the client.
 *
 * @module backend/controllers/battery_model/lithium_ion
 */

const express = require('express');
const router = express.Router();
const { predictRUL } = require('../../MLmodel/LiIonModel');
const joi = require('joi');
const User = require('../../models/Users');

/**
 * Handles POST requests for Lithium‑Ion battery data.
 *
 * @async
 * @function liIon
 * @param {Object} req Express request object. Expected `req.body` shape:
 *   @param {number} req.body.dischargeTime
 *   @param {number} req.body.decrement
 *   @param {number} req.body.maxVoltageDischarge
 *   @param {number} req.body.minVoltageCharge
 *   @param {number} req.body.timeAt4_15v
 *   @param {number} req.body.timeConstantCurrent
 *   @param {number} req.body.chargingTime
 *   @param {string} req.body.email
 * @param {Object} res Express response object.
 * @param {Function} next Express next middleware function.
 *
 * @returns {Promise<void>} Sends JSON response with prediction or error.
 *
 * @throws {Error} When an unexpected server error occurs.
 *
 * @example
 * // POST /api/battery/lithium-ion
 * // Body:
 * // {
 * //   "dischargeTime": 120,
 * //   "decrement": 0.5,
 * //   "maxVoltageDischarge": 4.2,
 * //   "minVoltageCharge": 3.0,
 * //   "timeAt4_15v": 30,
 * //   "timeConstantCurrent": 45,
 * //   "chargingTime": 60,
 * //   "email": "user@example.com"
 * // }
 */
const liIon = async (req, res, next) => {
    console.log('hi'); // Debug placeholder
    try {
        // Ensure a request body is present
        if (!req.body) {
            return res.status(400).json({ message: 'Request body is missing.' });
        }

        const {
            dischargeTime,
            decrement,
            maxVoltageDischarge,
            minVoltageCharge,
            timeAt4_15v,
            timeConstantCurrent,
            chargingTime,
            email,
        } = req.body;

        // Validate incoming data against the Joi schema
        const { error: validationError } = validateBatteryData(req.body);
        if (validationError) {
            return res.status(400).json({ message: validationError.details[0].message });
        }

        // Normalise e‑mail for lookup
        const formatted_email = email.toLowerCase();
        const user = await User.findOne({ email: formatted_email });
        if (!user) {
            return res.status(404).json({ message: 'User not found.' });
        }

        // Ensure the user is configured for Lithium‑Ion modeling
        if (user.batteryType !== 'Lithium-Ion') {
            return res.status(400).json({
                message:
                    'Battery Modeling is still in process, try using Lithium-Ion battery for now.',
            });
        }

        console.log(
            dischargeTime,
            decrement,
            maxVoltageDischarge,
            minVoltageCharge,
            timeAt4_15v,
            timeConstantCurrent,
            chargingTime,
            email,
        );

        // Invoke the Python ML model to obtain a RUL prediction
        const predictedRUL = await predictRUL(
            dischargeTime,
            decrement,
            maxVoltageDischarge,
            minVoltageCharge,
            timeAt4_15v,
            timeConstantCurrent,
            chargingTime,
        );

        // Guard against invalid model responses
        if (predictedRUL === null || isNaN(predictedRUL)) {
            return res.status(500).json({ message: 'Error predicting RUL from the model API.' });
        }

        // Keep only the most recent 100 battery data entries
        if (user.batteryData.length >= 100) {
            user.batteryData.shift();
        }

        console.log(typeof predictedRUL);

        // Append the new record with a timestamp
        user.batteryData.push({
            dischargeTime,
            decrement,
            maxVoltageDischarge,
            minVoltageCharge,
            timeAt4_15v,
            timeConstantCurrent,
            chargingTime,
            rul: predictedRUL,
            timestamp: new Date(),
        });

        // Persist changes to the database
        await user.save();

        // Respond with success and the computed RUL
        res.status(200).json({
            message: 'Battery data added successfully',
            user: user,
            batteryData: {
                dischargeTime,
                decrement,
                maxVoltageDischarge,
                minVoltageCharge,
                timeAt4_15v,
                timeConstantCurrent,
                chargingTime,
                rul: predictedRUL,
            },
        });
    } catch (error) {
        console.error('Server Error:', error);
        res.status(500).json({ message: 'Internal server error' });
    }
};

/**
 * Validates the structure and types of battery data submitted by the client.
 *
 * @function validateBatteryData
 * @param {Object} data The payload to validate.
 * @returns {{ error?: joi.ValidationError }} Validation result; `error` is populated on failure.
 *
 * @example
 * const { error } = validateBatteryData(req.body);
 * if (error) { /* handle validation error *\/ }
 */
function validateBatteryData(data) {
    const schema = joi.object({
        dischargeTime: joi.number().required(),
        decrement: joi.number().required(),
        maxVoltageDischarge: joi.number().required(),
        minVoltageCharge: joi.number().required(),
        timeAt4_15v: joi.number().required(),
        timeConstantCurrent: joi.number().required(),
        chargingTime: joi.number().required(),
        email: joi.string().email().required(),
    });

    return schema.validate(data);
}

// Register route – expects JSON payload
router.post('/lithium-ion', liIon);

module.exports = router;