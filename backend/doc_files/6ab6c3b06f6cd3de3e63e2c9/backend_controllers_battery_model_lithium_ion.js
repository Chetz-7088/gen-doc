/**
 * @fileoverview Controller for handling Lithium-Ion battery data submissions.
 * Provides an endpoint that validates incoming battery parameters, invokes the
 * machine‑learning model to predict Remaining Useful Life (RUL), stores the
 * result in the user's record, and returns the prediction to the client.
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
 * The function validates the request payload, checks that the user exists and
 * is configured for a Lithium‑Ion battery, calls the Python ML model to obtain
 * a RUL prediction, stores the data (capped at the most recent 100 entries) and
 * returns a JSON response.
 *
 * @async
 * @function liIon
 * @param {Object} req Express request object.
 * @param {Object} req.body Expected body fields:
 *   @param {number} dischargeTime
 *   @param {number} decrement
 *   @param {number} maxVoltageDischarge
 *   @param {number} minVoltageCharge
 *   @param {number} timeAt4_15v
 *   @param {number} timeConstantCurrent
 *   @param {number} chargingTime
 *   @param {string} email User's e‑mail address.
 * @param {Object} res Express response object.
 * @param {Function} next Express next‑middleware function.
 *
 * @returns {Promise<void>} Sends JSON response; does not return a value.
 *
 * @throws {Error} Propagates unexpected errors to the client as a 500 response.
 *
 * @example
 * // POST /api/battery/li-ion
 * // Body: { dischargeTime: 120, decrement: 0.5, ... , email: "user@example.com" }
 * // Response: { message: "Battery data added successfully", ... }
 */
const liIon = async (req, res, next) => {
    console.log('hi');
    try {
        // Ensure a body was sent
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

        // Ensure the user is configured for Lithium‑Ion batteries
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

        // Call the external Python model API to obtain a RUL prediction
        const predictedRUL = await predictRUL(
            dischargeTime,
            decrement,
            maxVoltageDischarge,
            minVoltageCharge,
            timeAt4_15v,
            timeConstantCurrent,
            chargingTime,
        );

        // Guard against unexpected model responses
        if (predictedRUL === null || isNaN(predictedRUL)) {
            return res.status(500).json({ message: 'Error predicting RUL from the model API.' });
        }

        // Keep only the most recent 100 battery data entries
        if (user.batteryData.length >= 100) {
            user.batteryData.shift();
        }

        console.log(typeof predictedRUL);

        // Append the new entry with a timestamp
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

        // Persist the updated user document
        await user.save();

        // Respond with the stored data and prediction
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
 * Validates the structure and types of the incoming battery data payload.
 *
 * @function validateBatteryData
 * @param {Object} data The request body to validate.
 * @returns {{ error?: joi.ValidationError, value: Object }} Result of Joi validation.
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

// Register the route handler for POST /li-ion
router.post('/li-ion', liIon);

module.exports = router;