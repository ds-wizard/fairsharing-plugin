import { makeJsonCodec } from '@ds-wizard/plugin-sdk/utils'
import { z } from 'zod'

// The wizard sends these settings to every signed-in user: the FAIRsharing key
// is here only as encrypted by the service.
export const SettingsDataSchema = z.object({
    encryptedKey: z.string(),
})

export type SettingsData = z.infer<typeof SettingsDataSchema>

export const SettingsDataCodec = makeJsonCodec(SettingsDataSchema, { encryptedKey: '' })
