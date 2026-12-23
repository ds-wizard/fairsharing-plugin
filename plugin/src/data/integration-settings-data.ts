import { makeJsonCodec } from '@ds-wizard/plugin-sdk/utils'
import { z } from 'zod'

export const RegistrySchema = z.enum(['standard', 'database', 'policy', 'collection'])

// none: plain search; boost: records the chosen policies recommend come first;
// only: offer just those records
export const PolicyModeSchema = z.enum(['none', 'boost', 'only'])

export const IntegrationSettingsDataSchema = z.object({
    registry: RegistrySchema,
    policyMode: PolicyModeSchema,
})

export type IntegrationSettingsData = z.infer<typeof IntegrationSettingsDataSchema>

export const IntegrationSettingsDataCodec = makeJsonCodec(IntegrationSettingsDataSchema, {
    registry: 'standard',
    policyMode: 'none',
})
