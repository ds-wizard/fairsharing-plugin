import { SettingsComponentProps } from '@ds-wizard/plugin-sdk/elements'
import { Alert, AlertTone } from '@ds-wizard/plugin-sdk/ui/Alert'
import { Button } from '@ds-wizard/plugin-sdk/ui/Button'
import { SecretField } from '@ds-wizard/plugin-sdk/ui/Field'
import { Inline, Stack } from '@ds-wizard/plugin-sdk/ui/Layout'
import { Muted } from '@ds-wizard/plugin-sdk/ui/Text'
import { useState } from 'react'

import { SettingsData } from '../data/settings-data'
import { ConnectionTest, testConnection } from '../service'

type Message = { tone: AlertTone; text: string }

const MESSAGES: Record<ConnectionTest['status'], Message> = {
    ok: { tone: 'success', text: 'The connection to FAIRsharing works.' },
    rejected: { tone: 'danger', text: 'FAIRsharing rejected the key.' },
    unavailable: {
        tone: 'warning',
        text: 'FAIRsharing did not answer as expected. Try again later.',
    },
    unreadable: {
        tone: 'danger',
        text: 'The saved key can no longer be read. Enter it again.',
    },
    noKey: { tone: 'warning', text: 'No key is set. Enter one to use the plugin.' },
    noEncryption: {
        tone: 'danger',
        text: 'The plugin service cannot store keys: its encryption key is missing or not valid.',
    },
}

export function Settings({ settings, onSettingsChange }: SettingsComponentProps<SettingsData>) {
    const [newKey, setNewKey] = useState('')
    const [testing, setTesting] = useState(false)
    const [message, setMessage] = useState<Message | null>(null)

    const test = async () => {
        setTesting(true)
        setMessage(null)
        try {
            const result = await testConnection(newKey.trim(), settings.encryptedKey)
            setMessage(MESSAGES[result.status])
            if (result.encryptedKey) {
                onSettingsChange({ ...settings, encryptedKey: result.encryptedKey })
                setNewKey('')
                setMessage({
                    tone: 'success',
                    text: 'The key works. Save the settings to start using it.',
                })
            }
        } catch {
            setMessage({
                tone: 'danger',
                text: 'The connection could not be tested: the plugin service is not available, or you may not change the settings of the organization.',
            })
        } finally {
            setTesting(false)
        }
    }

    const remove = () => {
        onSettingsChange({ ...settings, encryptedKey: '' })
        setMessage({ tone: 'info', text: 'Save the settings to remove the key.' })
    }

    return (
        <Stack>
            <Muted>
                {settings.encryptedKey
                    ? 'A FAIRsharing key is set. Enter another one to replace it.'
                    : 'No FAIRsharing key is set here. The default key of the plugin service is used, if it has one.'}
            </Muted>
            <SecretField
                label="FAIRsharing GraphQL key"
                value={newKey}
                onChange={setNewKey}
                disabled={testing}
                hint="Issued by FAIRsharing. It is tested first and stored encrypted."
            />
            <Inline>
                <Button variant="secondary" loading={testing} onClick={() => void test()}>
                    {newKey.trim() ? 'Test and use this key' : 'Test connection'}
                </Button>
                {settings.encryptedKey && (
                    <Button variant="dangerSecondary" disabled={testing} onClick={remove}>
                        Remove key
                    </Button>
                )}
            </Inline>
            {message && <Alert tone={message.tone}>{message.text}</Alert>}
        </Stack>
    )
}
